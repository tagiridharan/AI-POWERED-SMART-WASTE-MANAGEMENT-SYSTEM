"""End-to-end pipeline: input -> sensors -> AI verification -> sorting -> alerts."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .bins import ALERT_THRESHOLD, Bin
from .items import BINS, REJECT, WasteItem, random_item
from .power import PowerSystem
from .sensors import camera_predict, classify, read_sensors

CONFIDENCE_THRESHOLD = 0.95      # AI must be >= 95 % sure before bin placement
CONVEYOR_TRANSIT_S = 7.0         # 2 m belt


@dataclass
class Result:
    item: WasteItem
    outcome: str                 # placed | rejected | overflow | halted
    destination: str             # bin name or "manual_tray"
    sensor_cat: str = ""
    camera_cat: str = ""
    camera_conf: float = 0.0
    reason: str = ""
    correct: bool | None = None  # None when nothing was placed in a bin
    latency_s: float = 0.0


@dataclass
class Event:
    t_s: float
    level: str                   # INFO | ALERT | WARN
    message: str


class SmartBin:
    def __init__(self, seed: int | None = None, camera_accuracy: float = 0.975,
                 noise: float = 0.05, start_hour: float = 9.0, interval_s: float = 17.0,
                 cloud: float = 1.0, auto_empty: bool = False):
        self.rng = random.Random(seed)
        self.camera_accuracy = camera_accuracy
        self.noise = noise
        self.interval_s = interval_s
        self.start_hour = start_hour
        self.auto_empty = auto_empty
        self.t_s = 0.0
        self.estopped = False
        self.power = PowerSystem(cloud=cloud)
        self.bins = {b: Bin(name=b, rfid=f"BIN-{i + 1:02d}") for i, b in enumerate(BINS)}
        self.manual_tray: list[WasteItem] = []
        self.results: list[Result] = []
        self.events: list[Event] = []

    # ---- helpers -------------------------------------------------------
    @property
    def hour(self) -> float:
        return (self.start_hour + self.t_s / 3600.0) % 24.0

    def log(self, level: str, message: str) -> None:
        self.events.append(Event(self.t_s, level, message))

    def emergency_stop(self) -> None:
        self.estopped = True
        self.log("ALERT", "EMERGENCY STOP pressed - conveyor and arms halted")

    def reset(self) -> None:
        self.estopped = False
        self.log("INFO", "Manual override: system reset, resuming")

    # ---- core ----------------------------------------------------------
    def process(self, item: WasteItem) -> Result:
        """Run one item through the full pipeline and advance the clock."""
        if self.estopped or not self.power.online:
            why = "emergency stop" if self.estopped else "battery depleted"
            res = Result(item, "halted", "-", reason=why)
            self._tick(0.0)
            self.results.append(res)
            return res

        # Step 2: sensor detection
        reading = read_sensors(item, self.rng, self.noise)
        sensor_cat, _ = classify(reading)
        # Step 3: AI camera verification
        cam_cat, cam_conf = camera_predict(item, self.rng, self.camera_accuracy)
        latency = self.rng.uniform(0.9, 1.8)

        res = Result(item, "rejected", "manual_tray", sensor_cat, cam_cat, cam_conf, latency_s=latency)
        dest = self._decide(item, res, sensor_cat, cam_cat, cam_conf)

        # Step 4: automated sorting
        if dest is None:
            self.manual_tray.append(item)
        else:
            bin_ = self.bins[dest]
            if bin_.add(item.volume_l, item.weight_g):
                res.outcome, res.destination = "placed", dest
                res.correct = dest == item.true_bin
                self._check_alert(bin_)
            else:
                res.outcome, res.destination, res.reason = "overflow", "manual_tray", f"{dest} bin full"
                self.manual_tray.append(item)
                self.log("WARN", f"Overflow: '{item.name}' diverted to spillage tray ({dest} bin full)")

        self._tick(CONVEYOR_TRANSIT_S)
        self.results.append(res)
        return res

    def _decide(self, item, res: Result, sensor_cat, cam_cat, cam_conf) -> str | None:
        if item.bagged:
            res.reason = "bagged waste: sent to pre-sort station"
            return None
        if cam_conf < CONFIDENCE_THRESHOLD:
            res.reason = f"camera confidence {cam_conf:.2f} below {CONFIDENCE_THRESHOLD:.2f}"
            return None
        if sensor_cat == cam_cat:
            if cam_cat == REJECT:
                res.reason = "mixed/unsortable material"
                return None
            return cam_cat
        if sensor_cat == "metal" and cam_cat in BINS:
            res.reason = "metal false-positive overridden by camera"
            return cam_cat
        res.reason = f"sensor ({sensor_cat}) and camera ({cam_cat}) disagree"
        return None

    def _check_alert(self, b: Bin) -> None:
        if b.fill >= ALERT_THRESHOLD and not b.alerted:
            b.alerted = True
            self.log("ALERT", f"BIN FULL: {b.name} ({b.rfid}) at {b.fill:.0%} - buzzer + IoT notification sent")
            if self.auto_empty:
                self.log("INFO", f"Collection crew emptied {b.name}")
                b.empty()

    def _tick(self, conveyor_s: float) -> None:
        dt = self.interval_s
        self.power.step(self.hour, dt, conveyor_s)
        self.t_s += dt
        if not self.power.online and not self.estopped:
            self.log("ALERT", "Battery depleted - system in safe shutdown")

    # ---- reporting -----------------------------------------------------
    def summary(self) -> dict:
        placed = [r for r in self.results if r.outcome == "placed"]
        correct = [r for r in placed if r.correct]
        rejected = [r for r in self.results if r.outcome in ("rejected", "overflow")]
        reasons: dict[str, int] = {}
        for r in rejected:
            key = r.reason
            if key.startswith("camera confidence"):
                key = "low camera confidence"
            elif key.startswith("sensor ("):
                key = "sensor/camera disagree"
            elif key.endswith("bin full"):
                key = "bin full (overflow)"
            elif key.startswith("bagged"):
                key = "bagged waste"
            reasons[key] = reasons.get(key, 0) + 1
        lat = [r.latency_s for r in self.results if r.latency_s]
        return {
            "items_total": len(self.results),
            "placed": len(placed),
            "placement_accuracy_pct": round(100 * len(correct) / len(placed), 2) if placed else None,
            "sent_to_manual_tray": len(rejected),
            "manual_tray_reasons": reasons,
            "avg_classification_s": round(sum(lat) / len(lat), 2) if lat else None,
            "bins": {n: {"rfid": b.rfid, "fill_pct": round(100 * b.fill, 1), "items": b.count,
                         "kg": round(b.weight_g / 1000, 2)} for n, b in self.bins.items()},
            "power": {"solar_generated_wh": round(self.power.solar_wh, 1),
                      "consumed_wh": round(self.power.load_wh, 1),
                      "battery_pct": round(self.power.battery_pct, 1)},
            "simulated_hours": round(self.t_s / 3600, 2),
            "alerts": [f"[{e.t_s/60:7.1f} min] {e.message}" for e in self.events if e.level == "ALERT"],
        }


def run(n_items: int, estop_at: int | None = None, **kwargs) -> SmartBin:
    sim = SmartBin(**kwargs)
    for i in range(n_items):
        if estop_at is not None and i == estop_at:
            sim.emergency_stop()
        sim.process(random_item(sim.rng))
    return sim

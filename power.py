"""Solar + battery model (2 kW array, 10 kWh pack, 500 W conveyor motor)."""
from __future__ import annotations

import math

PANEL_PEAK_W = 2000.0
BATTERY_WH = 10_000.0
MPPT_EFFICIENCY = 0.97
CHARGE_EFFICIENCY = 0.95
BASE_LOAD_W = 60.0        # controller, sensors, camera, IoT modem
CONVEYOR_W = 500.0
LIGHT_W = 100.0           # LED flood light (PIR-triggered, dusk to dawn)


def is_night(hour: float) -> bool:
    return hour < 6.0 or hour >= 18.0


class PowerSystem:
    def __init__(self, cloud: float = 1.0):
        self.cloud = cloud               # 1.0 = clear sky, 0.2 = heavy cloud
        self.battery_wh = BATTERY_WH
        self.solar_wh = 0.0
        self.load_wh = 0.0
        self.online = True

    def solar_w(self, hour: float) -> float:
        if is_night(hour):
            return 0.0
        return PANEL_PEAK_W * math.sin(math.pi * (hour - 6.0) / 12.0) * self.cloud * MPPT_EFFICIENCY

    def step(self, hour: float, dt_s: float, conveyor_s: float) -> bool:
        """Advance dt_s seconds. conveyor_s = seconds the motor ran in that window."""
        dt_s = max(dt_s, 1e-6)
        conveyor_s = min(conveyor_s, dt_s)
        light_s = min(dt_s, conveyor_s + 30.0) if is_night(hour) else 0.0
        load_wh = (BASE_LOAD_W * dt_s + CONVEYOR_W * conveyor_s + LIGHT_W * light_s) / 3600.0
        gen_wh = self.solar_w(hour) * dt_s / 3600.0
        self.solar_wh += gen_wh
        self.load_wh += load_wh
        net = gen_wh - load_wh
        self.battery_wh += net * CHARGE_EFFICIENCY if net > 0 else net
        self.battery_wh = min(self.battery_wh, BATTERY_WH)
        if self.battery_wh <= 0:
            self.battery_wh = 0.0
            self.online = False          # brown-out: system halts safely
        elif self.battery_wh > 0.05 * BATTERY_WH:
            self.online = True
        return self.online

    @property
    def battery_pct(self) -> float:
        return 100.0 * self.battery_wh / BATTERY_WH

"""Command-line simulator for the Smart Solar Bin.

Examples:
    python main.py                       # 300 items, daytime
    python main.py --items 1000 --auto-empty
    python main.py --start-hour 20 --cloud 0.3 --verbose
    python main.py --estop-at 50         # test the emergency stop
    python main.py --json out.json
"""
import argparse
import json

from smartbin.pipeline import run


def main() -> None:
    p = argparse.ArgumentParser(description="Smart Solar Bin simulator")
    p.add_argument("--items", type=int, default=300)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--start-hour", type=float, default=9.0, help="clock hour 0-24 (night = before 6 / after 18)")
    p.add_argument("--interval", type=float, default=17.0, help="seconds between items (500 kg/day ~ 17 s)")
    p.add_argument("--cloud", type=float, default=1.0, help="1.0 clear sky ... 0.2 heavy cloud")
    p.add_argument("--camera-accuracy", type=float, default=0.975)
    p.add_argument("--noise", type=float, default=0.05, help="sensor noise (std-dev)")
    p.add_argument("--auto-empty", action="store_true", help="collection crew empties bins when alerted")
    p.add_argument("--estop-at", type=int, default=None, help="press emergency stop at item N")
    p.add_argument("--verbose", action="store_true", help="print every item")
    p.add_argument("--json", metavar="PATH", help="write summary as JSON")
    a = p.parse_args()

    sim = run(a.items, estop_at=a.estop_at, seed=a.seed, camera_accuracy=a.camera_accuracy,
              noise=a.noise, start_hour=a.start_hour, interval_s=a.interval,
              cloud=a.cloud, auto_empty=a.auto_empty)

    if a.verbose:
        for i, r in enumerate(sim.results, 1):
            mark = {"placed": "OK " if r.correct else "BAD", "rejected": "REJ", "overflow": "OVF", "halted": "HLT"}[r.outcome]
            print(f"{i:4d} {mark} {r.item.name:<32} -> {r.destination:<24} {r.reason}")
        print()

    s = sim.summary()
    print("=== Smart Solar Bin - simulation report ===")
    print(f"Items processed : {s['items_total']}  ({s['simulated_hours']} simulated hours)")
    print(f"Placed in bins  : {s['placed']}  | accuracy {s['placement_accuracy_pct']}%")
    print(f"Manual tray     : {s['sent_to_manual_tray']}  {s['manual_tray_reasons']}")
    print(f"Avg classify    : {s['avg_classification_s']} s/item")
    print("\nBins:")
    for name, b in s["bins"].items():
        bar = "#" * int(b["fill_pct"] / 5)
        print(f"  {name:<24} {b['rfid']}  {b['fill_pct']:5.1f}% [{bar:<20}] {b['items']:3d} items, {b['kg']} kg")
    pw = s["power"]
    print(f"\nPower: solar {pw['solar_generated_wh']} Wh, used {pw['consumed_wh']} Wh, battery {pw['battery_pct']}%")
    if s["alerts"]:
        print("\nAlerts:")
        for line in s["alerts"]:
            print("  " + line)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(s, f, indent=2)
        print(f"\nSaved {a.json}")


if __name__ == "__main__":
    main()

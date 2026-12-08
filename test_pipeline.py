import random
import unittest

from smartbin.items import make_item
from smartbin.pipeline import SmartBin, run


def perfect(seed=1, **kw):
    return SmartBin(seed=seed, camera_accuracy=1.0, noise=0.0, **kw)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(0)

    def test_simple_items_go_to_correct_bins(self):
        sim = perfect()
        for name, expected in [("aluminium can", "metal"), ("glass bottle", "glass"),
                               ("banana peel", "organic"), ("PET bottle", "plastic_recyclable"),
                               ("styrofoam tray", "plastic_non_recyclable"), ("newspaper", "paper")]:
            r = sim.process(make_item(name, self.rng))
            self.assertEqual((r.outcome, r.destination), ("placed", expected), name)

    def test_foil_wrapper_metal_false_positive_overridden(self):
        r = perfect().process(make_item("foil-lined snack wrapper", self.rng))
        self.assertEqual(r.sensor_cat, "metal")
        self.assertEqual(r.destination, "plastic_non_recyclable")

    def test_bagged_waste_goes_to_manual_tray(self):
        r = perfect().process(make_item("PET bottle", self.rng, bagged=True))
        self.assertEqual(r.outcome, "rejected")

    def test_known_limitations_are_rejected_not_misrouted(self):
        for name in ["ceramic cup", "coated paper cup", "greasy pizza box"]:
            r = perfect().process(make_item(name, self.rng))
            self.assertEqual(r.outcome, "rejected", name)

    def test_bin_full_alert_and_overflow(self):
        sim = perfect()
        for _ in range(200):
            sim.process(make_item("cardboard box", self.rng))
        self.assertTrue(any("BIN FULL" in e.message for e in sim.events))
        self.assertTrue(any(r.outcome == "overflow" for r in sim.results))

    def test_emergency_stop_halts_processing(self):
        sim = perfect()
        sim.emergency_stop()
        self.assertEqual(sim.process(make_item("newspaper", self.rng)).outcome, "halted")
        sim.reset()
        self.assertEqual(sim.process(make_item("newspaper", self.rng)).outcome, "placed")

    def test_night_run_drains_battery_slowly(self):
        sim = run(200, seed=3, start_hour=20.0)
        self.assertLess(sim.power.battery_pct, 100.0)
        self.assertGreater(sim.power.battery_pct, 90.0)

    def test_default_run_accuracy_is_high(self):
        s = run(500, seed=42).summary()
        self.assertGreater(s["placement_accuracy_pct"], 98.0)


if __name__ == "__main__":
    unittest.main()

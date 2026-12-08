"""Simulated sensor array, sensor-fusion classifier and AI camera."""
from __future__ import annotations

import random
from dataclasses import dataclass

from .items import BINS, REJECT, WasteItem


@dataclass
class Reading:
    metal: float
    glass: float
    plastic: float
    fibre: float
    moisture: float
    recyclable_resin: bool
    weight_g: float


def read_sensors(item: WasteItem, rng: random.Random, noise: float = 0.05) -> Reading:
    """Inductive metal, optical glass, NIR plastic/fibre, moisture and load cell."""
    def n(v: float) -> float:
        return min(1.0, max(0.0, v + rng.gauss(0, noise)))

    resin = item.recyclable_resin
    # resin-code misread rate scales with sensor noise (3 % at the default noise)
    if item.plastic > 0.5 and rng.random() < noise * 0.6:
        resin = not resin
    return Reading(
        metal=n(item.metal),
        glass=n(item.glass_optical),
        plastic=n(item.plastic),
        fibre=n(item.fibre),
        moisture=n(item.moisture),
        recyclable_resin=resin,
        weight_g=item.weight_g * rng.uniform(0.97, 1.03),
    )


def classify(r: Reading) -> tuple[str, float]:
    """Rule-based sensor fusion -> (category, confidence)."""
    if r.metal > 0.5:
        return "metal", r.metal
    if r.glass > 0.6:
        return "glass", r.glass
    if r.plastic > 0.6 and r.fibre > 0.6:
        return REJECT, min(r.plastic, r.fibre)          # mixed material
    if r.plastic > 0.6:
        cat = "plastic_recyclable" if r.recyclable_resin else "plastic_non_recyclable"
        return cat, r.plastic
    if r.fibre > 0.6:
        return "paper", r.fibre
    if r.moisture > 0.5:
        return "organic", r.moisture
    return REJECT, 0.0


# categories the camera model is most likely to confuse
CONFUSABLE = {
    "metal": ["glass"],
    "glass": ["plastic_recyclable", "metal"],
    "organic": ["paper"],
    "plastic_recyclable": ["plastic_non_recyclable", "glass"],
    "plastic_non_recyclable": ["plastic_recyclable", "paper"],
    "paper": ["organic", "plastic_non_recyclable"],
    REJECT: ["glass", "paper"],
}


def camera_predict(item: WasteItem, rng: random.Random, accuracy: float = 0.975) -> tuple[str, float]:
    """Stand-in for the edge-AI vision model (Jetson Nano class).

    Replace this function with a real model call (e.g. a TFLite / PyTorch
    classifier trained on a waste-image dataset) to move beyond simulation.
    """
    if item.greasy:                                    # optical recognition is bypassed
        return rng.choice(BINS), rng.uniform(0.55, 0.85)
    if rng.random() < accuracy:
        return item.true_bin, rng.uniform(0.95, 0.995)
    return rng.choice(CONFUSABLE[item.true_bin]), rng.uniform(0.60, 0.99)

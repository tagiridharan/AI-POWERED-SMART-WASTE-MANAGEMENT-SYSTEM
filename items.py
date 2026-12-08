"""Waste item catalogue and random item generator."""
from __future__ import annotations

import random
from dataclasses import dataclass

# The six sorting bins from the design. "reject" is the manual-correction tray.
BINS = [
    "metal",
    "glass",
    "organic",
    "plastic_recyclable",
    "plastic_non_recyclable",
    "paper",
]
REJECT = "reject"


@dataclass
class WasteItem:
    name: str
    true_bin: str            # one of BINS, or REJECT for unsortable items
    weight_g: float
    volume_l: float
    # "physical" properties that the sensors measure (0..1)
    metal: float = 0.0
    glass_optical: float = 0.0
    plastic: float = 0.0
    fibre: float = 0.0
    moisture: float = 0.1
    recyclable_resin: bool = False
    greasy: bool = False     # grease-soaked: bypasses optical recognition
    bagged: bool = False     # wrapped in a plastic bag


# name, true bin, weight range (g), volume (L), signals, sampling weight
CATALOG = [
    ("aluminium can", "metal", (12, 20), 0.35, dict(metal=1.0), 5),
    ("steel food tin", "metal", (60, 140), 0.50, dict(metal=1.0), 3),
    ("bottle cap", "metal", (2, 5), 0.02, dict(metal=1.0), 4),
    # foil lining triggers the metal sensor - the "sensor interference" challenge
    ("foil-lined snack wrapper", "plastic_non_recyclable", (2, 6), 0.05,
     dict(metal=0.9, plastic=0.9), 5),
    ("glass bottle", "glass", (180, 400), 0.60, dict(glass_optical=0.95), 4),
    ("glass jar", "glass", (150, 350), 0.50, dict(glass_optical=0.95), 3),
    # looks like glass to the optical sensor - known limitation
    ("ceramic cup", REJECT, (200, 350), 0.40, dict(glass_optical=0.8), 1),
    ("banana peel", "organic", (40, 120), 0.20, dict(moisture=0.85), 8),
    ("vegetable scraps", "organic", (60, 200), 0.30, dict(moisture=0.80), 8),
    ("cooked rice", "organic", (80, 250), 0.30, dict(moisture=0.90), 4),
    ("PET bottle", "plastic_recyclable", (18, 35), 0.50,
     dict(plastic=0.95, recyclable_resin=True, moisture=0.05), 8),
    ("HDPE container", "plastic_recyclable", (30, 80), 0.40,
     dict(plastic=0.95, recyclable_resin=True), 4),
    ("styrofoam tray", "plastic_non_recyclable", (3, 10), 0.40, dict(plastic=0.9), 4),
    ("plastic straw", "plastic_non_recyclable", (0.5, 1.5), 0.02, dict(plastic=0.9), 4),
    ("multilayer pouch", "plastic_non_recyclable", (3, 9), 0.10, dict(plastic=0.9), 3),
    ("newspaper", "paper", (50, 200), 0.40, dict(fibre=0.95), 6),
    ("cardboard box", "paper", (80, 300), 0.80, dict(fibre=0.95), 5),
    ("office paper", "paper", (5, 40), 0.10, dict(fibre=0.95), 5),
    # plastic-coated paper = mixed material, cannot be sorted - known limitation
    ("coated paper cup", REJECT, (8, 15), 0.20, dict(fibre=0.8, plastic=0.8), 2),
    # grease soaks through and blinds optical recognition - known limitation
    ("greasy pizza box", "paper", (100, 200), 0.70,
     dict(fibre=0.3, moisture=0.7, greasy=True), 2),
]

BAG_PROBABILITY = 0.08


def make_item(name: str, rng: random.Random, bagged: bool = False) -> WasteItem:
    for n, true_bin, (lo, hi), vol, props, _w in CATALOG:
        if n == name:
            return WasteItem(
                name=("bagged " + n) if bagged else n,
                true_bin=true_bin,
                weight_g=round(rng.uniform(lo, hi), 1),
                volume_l=vol,
                bagged=bagged,
                **props,
            )
    raise KeyError(f"unknown item: {name}")


def random_item(rng: random.Random) -> WasteItem:
    names = [c[0] for c in CATALOG]
    weights = [c[5] for c in CATALOG]
    name = rng.choices(names, weights=weights, k=1)[0]
    return make_item(name, rng, bagged=rng.random() < BAG_PROBABILITY)

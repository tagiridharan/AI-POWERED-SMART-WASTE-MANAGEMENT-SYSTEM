"""50 L bins with RFID tag, fill tracking and bin-full alerts."""
from __future__ import annotations

from dataclasses import dataclass

BIN_CAPACITY_L = 50.0
ALERT_THRESHOLD = 0.90


@dataclass
class Bin:
    name: str
    rfid: str
    capacity_l: float = BIN_CAPACITY_L
    level_l: float = 0.0
    weight_g: float = 0.0
    count: int = 0
    alerted: bool = False

    @property
    def fill(self) -> float:
        return self.level_l / self.capacity_l

    def add(self, volume_l: float, weight_g: float) -> bool:
        if self.level_l + volume_l > self.capacity_l:
            return False
        self.level_l += volume_l
        self.weight_g += weight_g
        self.count += 1
        return True

    def empty(self) -> None:
        self.level_l = 0.0
        self.weight_g = 0.0
        self.count = 0
        self.alerted = False

"""Seeded random numbers that stay the same in every Python version.

Python guarantees that random.Random(seed).random() gives the same sequence for the
same integer seed in every version. Every other draw here is built on random() alone.
"""

import math
import random
from collections.abc import Sequence
from decimal import Decimal
from typing import TypeVar

T = TypeVar("T")


class Rng:
    def __init__(self, seed: int):
        self._random = random.Random(seed)

    def random(self) -> float:
        return self._random.random()

    def uniform(self, low: float, high: float) -> float:
        return low + (high - low) * self.random()

    def randint(self, low: int, high: int) -> int:
        """Integer from low to high, both included."""
        return low + min(int(self.random() * (high - low + 1)), high - low)

    def chance(self, probability: float) -> bool:
        return self.random() < probability

    def choice(self, items: Sequence[T]) -> T:
        return items[self.randint(0, len(items) - 1)]

    def weighted(self, items: Sequence[T], weights: Sequence[float]) -> T:
        total = sum(weights)
        point = self.random() * total
        running = 0.0
        for item, weight in zip(items, weights):
            running += weight
            if point < running:
                return item
        return items[-1]

    def normal(self, mean: float, sd: float) -> float:
        """Box-Muller transform, using two draws."""
        u1 = 1.0 - self.random()  # in (0, 1], so log is defined
        u2 = self.random()
        return mean + sd * math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)

    def decimal_step(self, low: str, high: str, step: str) -> Decimal:
        """A multiple of `step` from low to high, both included."""
        lo, hi, st = Decimal(low), Decimal(high), Decimal(step)
        count = int((hi - lo) / st)
        return lo + st * self.randint(0, count)

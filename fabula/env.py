"""Envelopes: target shapes over normalized screen time, after SuperCollider's Env.

Env(levels, times, curve): len(times) == len(levels) - 1, times are relative and get
normalized to sum to 1. curve 0 is linear; positive bends late, negative bends early
(SC's convention), per segment or one value for all.
"""
from __future__ import annotations

import math
from collections.abc import Sequence


class Env:
    def __init__(self, levels: Sequence[float], times: Sequence[float] | None = None,
                 curve: float | Sequence[float] = 0.0, name: str = ""):
        if times is None:
            times = [1.0] * (len(levels) - 1)
        if len(times) != len(levels) - 1:
            raise ValueError("need one time per segment")
        total = sum(times)
        self.levels = [float(v) for v in levels]
        self.times = [t / total for t in times]
        self.curves = list(curve) if isinstance(curve, Sequence) else [float(curve)] * len(times)
        self.name = name

    def at(self, x: float) -> float:
        x = min(max(x, 0.0), 1.0)
        start = 0.0
        for i, dt in enumerate(self.times):
            if x <= start + dt or i == len(self.times) - 1:
                u = (x - start) / dt if dt > 0 else 1.0
                a, b, c = self.levels[i], self.levels[i + 1], self.curves[i]
                if abs(c) < 1e-6:
                    return a + (b - a) * u
                return a + (b - a) * (1 - math.exp(c * u)) / (1 - math.exp(c))
            start += dt
        return self.levels[-1]

    def sample(self, n: int) -> list[float]:
        return [self.at(i / (n - 1)) for i in range(n)]

    def __repr__(self) -> str:
        return f"Env({self.name or self.levels})"


# Reagan et al. 2016: the six arcs that dominate 1,327 Gutenberg books (fortune over time).
REAGAN = {
    "rags_to_riches": Env([-1, 1], name="rags to riches"),
    "tragedy": Env([1, -1], name="tragedy"),
    "man_in_hole": Env([0.4, -1, 0.8], [0.55, 0.45], name="man in a hole"),
    "icarus": Env([-0.5, 1, -1], name="Icarus"),
    "cinderella": Env([-0.6, 0.6, -0.6, 1], [0.35, 0.35, 0.3], name="Cinderella"),
    "oedipus": Env([0.6, -0.6, 0.6, -1], [0.35, 0.35, 0.3], name="Oedipus"),
}

# Freytag's pyramid as a tension target (craft, grade C): exposition, rising action,
# climax near three quarters, falling action, denouement.
FREYTAG = Env([0.1, 0.25, 1.0, 0.3, 0.1], [0.12, 0.6, 0.1, 0.18], curve=[0, 2, -2, 0], name="Freytag")


def _zscore(v: list[float]) -> list[float]:
    m = sum(v) / len(v)
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / len(v))
    return [(x - m) / sd for x in v] if sd > 1e-12 else [0.0] * len(v)


def fit(env: Env, values: list[float]) -> dict[str, float]:
    """Shape match between an envelope and a signal sampled evenly over the runtime.
    r: Pearson correlation. rmse: after z-scoring both, so only shape counts."""
    target = env.sample(len(values))
    a, b = _zscore(values), _zscore(target)
    r = sum(x * y for x, y in zip(a, b)) / len(a)
    rmse = math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)) / len(a))
    return {"r": r, "rmse": rmse}

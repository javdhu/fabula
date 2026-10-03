"""Calibration against human data.

love_field(): continuous felt-suspense ratings (9-point slider, 25 Hz, about 34 viewers per
condition) for Love Field from Bente et al. 2022 (data/osf-suspense), against the model's
signals for scores/love_field.py, at 1 Hz. Correlations are reported at the best lag in
0-10 s (sliders trail the screen). One film: a sanity check, not a fit.
"""
from __future__ import annotations

import math
from pathlib import Path

from .load import load
from .reader import Reading, read

DATA = Path("data/osf-suspense")
FILM_START = 123  # s into the recording where the film begins (2.05 min, Fig. 2)
CONDITIONS = {"A": "audio-visual", "S": "audio only", "V": "video only"}
CANDIDATES = ["suspense_rate", "uncertainty", "dread", "curiosity", "irony", "surprise", "fortune"]


def human_curve(cond: str) -> list[float]:
    rows = [line.rstrip("\n").split("\t") for line in open(DATA / f"{cond}_RTR.TXT")][1:]
    per_s = []
    for sec in range(len(rows) // 25):
        vals = [float(x) for r in rows[sec * 25:(sec + 1) * 25] for x in r[1:] if x.strip()]
        per_s.append(sum(vals) / len(vals))
    return per_s


def model_curve(r: Reading, name: str) -> list[float]:
    """1 Hz samples. `uncertainty` is EFK suspense without the hazard: concern x gini summed
    over open outcome questions, a level rather than a rate."""
    out = []
    for t in range(int(r.cut.runtime)):
        tt = t + 0.5
        if name == "uncertainty":
            row = next((x for x in r.rows if x.t0 <= tt < x.t1), r.rows[-1])
            out.append(sum(w for _, w in row.pending))
        else:
            out.append(r.value_at(name, tt))
    return out


def pearson(a: list[float], b: list[float]) -> float | None:
    n = min(len(a), len(b))
    a, b = a[:n], b[:n]
    ma, mb = sum(a) / n, sum(b) / n
    va, vb = sum((x - ma) ** 2 for x in a), sum((y - mb) ** 2 for y in b)
    if va < 1e-12 or vb < 1e-12:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def best_lag(model: list[float], human: list[float], max_lag: int = 10) -> tuple[float | None, int]:
    best: tuple[float | None, int] = (None, 0)
    for lag in range(max_lag + 1):
        r = pearson(model[: len(model) - lag] if lag else model, human[lag:])
        if r is not None and (best[0] is None or r > best[0]):
            best = (r, lag)
    return best


def love_field(score: str = "scores/love_field.py") -> dict:
    cut = load(score)[0]
    r = read(cut)
    n = int(cut.runtime)
    humans = {c: human_curve(c)[FILM_START:FILM_START + n] for c in CONDITIONS}
    result = {"runtime": n, "signals": {}, "humans": humans, "model": {}}
    for name in CANDIDATES:
        m = model_curve(r, name)
        result["model"][name] = m
        result["signals"][name] = {c: best_lag(m, h) for c, h in humans.items()}
    # Nulls that know only where the reveal is (the shot that settles most questions), to show
    # how much of r is the before/after step any model would get.
    reveal = int(max(r.rows, key=lambda x: x.signals["surprise"]).t0)
    nulls = {
        "null: step": [1.0 if t < reveal else 0.0 for t in range(n)],
        "null: ramp": [t / reveal if t < reveal else 0.0 for t in range(n)],
    }
    for name, m in nulls.items():
        result["signals"][name] = {c: best_lag(m, h) for c, h in humans.items()}
    # Within the build-up only (titles to reveal), where a step can't help.
    result["before_reveal"] = {}
    for name in CANDIDATES + list(nulls):
        m = result["model"].get(name) or nulls[name]
        result["before_reveal"][name] = {c: best_lag(m[:reveal], h[:reveal]) for c, h in humans.items()}
    return result


def main() -> None:
    res = love_field()
    print(f"Love Field, {res['runtime']} s at 1 Hz. Pearson r with mean human suspense (best lag, s):")
    print(f"  {'signal':<14}" + "".join(f"{v:>18}" for v in CONDITIONS.values()))
    for title, table in (("whole film", res["signals"]), ("build-up only (before the reveal)", res["before_reveal"])):
        print(f"  {title}")
        for name, by in table.items():
            cells = "".join(f"{'flat':>18}" if r is None else f"{r:>12.2f} @{lag:>2}s  " for r, lag in by.values())
            print(f"  {name:<14}{cells}")


if __name__ == "__main__":
    main()

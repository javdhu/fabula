"""Does a recreation land like its source? Compares two measure.json files beat by beat
(they must share a skeleton, so beat i plays the same role in both).

    uv run python -m fabula.compare runs/monkeys_paw_opus/original runs/paw_shape_2/original
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .measure import SIGNALS, _pearson


def compare(a: Path, b: Path) -> dict:
    x = json.loads((a / "measure.json").read_text())
    y = json.loads((b / "measure.json").read_text())
    out = {"signals": {}, "beliefs": []}
    for s in SIGNALS:
        out["signals"][s] = {
            "designs": _pearson(x["designed"][s], y["designed"][s]),
            "source: design~audience": x["agreement"][s],
            "remake: design~audience": y["agreement"][s],
            "source audience~remake audience": _pearson(x["measured"][s], y["measured"][s]),
        }
    for (qa, ta), (qb, tb) in zip(x["beliefs"].items(), y["beliefs"].items()):
        out["beliefs"].append((qa, qb, _pearson([v[1] for v in ta], [v[1] for v in tb])))
    return out


def main() -> None:
    a, b = Path(sys.argv[1]), Path(sys.argv[2])
    res = compare(a, b)
    f = lambda v: "flat" if v is None else f"{v:.2f}"
    cols = list(next(iter(res["signals"].values())))
    print(f"{'signal':<15}" + "".join(f"{c:>34}" for c in cols))
    for s, row in res["signals"].items():
        print(f"{s:<15}" + "".join(f"{f(v):>34}" for v in row.values()))
    print("belief in the truth, source audience ~ remake audience:")
    for qa, qb, v in res["beliefs"]:
        print(f"  {qa} ~ {qb}: {f(v)}")


if __name__ == "__main__":
    main()

"""fabula curves SCORE [--cut NAME] [--json PATH] [--png PATH]
fabula scope SCORE [--port 8796]"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .load import load
from .reader import read

SIGNALS = ["suspense_rate", "surprise", "curiosity", "irony", "secret", "dread", "fortune"]
BARS = " ▁▂▃▄▅▆▇█"


def spark(values: list[float], scale: float) -> str:
    if scale <= 0:
        return BARS[0] * len(values)
    return "".join(BARS[min(8, max(0, round(abs(v) / scale * 8)))] for v in values)


def curves(args: argparse.Namespace) -> None:
    cuts = [c for c in load(args.score) if args.cut in (None, c.name)]
    readings = [read(c) for c in cuts]
    for sig in SIGNALS:
        scale = max((abs(v) for r in readings for v in r.series(sig)), default=0.0)
        print(f"{sig}  (max {scale:.3f})")
        for r in readings:
            print(f"  {r.cut.name:>12} {spark(r.series(sig), scale)}")
    print()
    for r in readings:
        print(f"{r.cut.story.title} / {r.cut.name}")
        print(f"  {'#':>2} {'t':>6} {'dur':>5}  {'susp/s':>7} {'surpr':>6} {'curio':>6} {'irony':>6} {'secret':>6} {'dread':>6} {'fortune':>7}  shot")
        for row in r.rows:
            s = row.signals
            print(f"  {row.i:>2} {row.t0:>6.0f} {row.t1 - row.t0:>5.0f}  {s['suspense_rate']:>7.4f} {s['surprise']:>6.3f}"
                  f" {s['curiosity']:>6.3f} {s['irony']:>6.3f} {s['secret']:>6.3f} {s['dread']:>6.3f} {s['fortune']:>7.3f}  {row.text[:48]}")
        print("  " + "  ".join(f"{k}={v:.3f}" for k, v in r.summary().items()))
        for sig, f in r.fits().items():
            print(f"  fit {sig} to {r.cut.targets[sig].name}: r={f['r']:.2f} rmse={f['rmse']:.2f}")
        print()
    if args.json:
        Path(args.json).write_text(json.dumps([{
            "story": r.cut.story.title, "cut": r.cut.name, "summary": r.summary(),
            "rows": [{"i": x.i, "t0": x.t0, "t1": x.t1, "text": x.text, "signals": x.signals,
                      "beliefs": x.beliefs, "liking": x.liking} for x in r.rows],
        } for r in readings], indent=1))
    if args.png:
        from .plot import plot
        plot(readings, args.png)


def main() -> None:
    ap = argparse.ArgumentParser(prog="fabula")
    sub = ap.add_subparsers(required=True)
    c = sub.add_parser("curves", help="read a score and print its signal curves")
    c.add_argument("score")
    c.add_argument("--cut")
    c.add_argument("--json")
    c.add_argument("--png")
    c.set_defaults(fn=curves)
    sc = sub.add_parser("scope", help="serve a live page of a score's curves")
    sc.add_argument("score")
    sc.add_argument("--port", type=int, default=8796)
    sc.set_defaults(fn=lambda a: __import__("fabula.scope").scope.serve(Path(a.score), a.port))
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()

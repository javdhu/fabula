"""fabula curves SCORE [--cut NAME] [--json PATH] [--png PATH]
fabula scope SCORE [--port 8796]
fabula render SCORE --cut NAME [--repair N] [--no-probe]
fabula measure SCORE --cut NAME [--panel 3]"""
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


def render_cmd(args: argparse.Namespace) -> None:
    from .render import render, save
    cut = next((c for c in load(args.score) if c.name == args.cut), None)
    if cut is None:
        raise SystemExit(f"no cut {args.cut!r} in {args.score}")
    res = render(cut, writer=args.writer, prober=args.prober, do_probe=not args.no_probe,
                 repairs=args.repair)
    out = Path(args.out or f"runs/{Path(args.score).stem}/{cut.name}")
    save(res, out)
    print(f"{out}/shotlist.md  flags: {len(res.flags)}  repairs: {len(res.repairs)}")
    for f in res.flags:
        print(f"  {f.kind}: {f.note}")


def measure_cmd(args: argparse.Namespace) -> None:
    from .measure import measure, save
    cut = next((c for c in load(args.score) if c.name == args.cut), None)
    if cut is None:
        raise SystemExit(f"no cut {args.cut!r} in {args.score}")
    folder = Path(f"runs/{Path(args.score).stem}/{cut.name}")
    if args.text:
        from .transcribe import paragraphs
        paras = paragraphs(Path(args.text).read_text())
        shots = [{"shot": i + 1, "action": " ".join(paras[a:z + 1])} for i, (a, z) in enumerate(cut.source)]
    else:
        shots = json.loads(Path(args.render or folder / "render.json").read_text())["shots"]
    m = measure(cut, shots, panel=args.panel, model=args.model)
    save(m, folder)
    print(f"{folder}/measure.md")
    for k, v in m.agreement.items():
        print(f"  r {k}: {'flat' if v is None else f'{v:.2f}'}")
    for f in m.flags:
        print(f"  {f}")
    for label, shots in m.new_questions.items():
        print(f"  new question: {label} (shots {shots})")


def main() -> None:
    ap = argparse.ArgumentParser(prog="fabula")
    sub = ap.add_subparsers(required=True)
    c = sub.add_parser("curves", help="read a score and print its signal curves")
    c.add_argument("score")
    c.add_argument("--cut")
    c.add_argument("--json")
    c.add_argument("--png")
    c.set_defaults(fn=curves)
    rd = sub.add_parser("render", help="write a cut as a shot list and probe it for leaks")
    rd.add_argument("score")
    rd.add_argument("--cut", required=True)
    rd.add_argument("--writer", default="opus")
    rd.add_argument("--prober", default="sonnet")
    rd.add_argument("--no-probe", action="store_true")
    rd.add_argument("--repair", type=int, default=1)
    rd.add_argument("--out")
    rd.set_defaults(fn=render_cmd)
    ms = sub.add_parser("measure", help="run a viewer panel over a rendered cut")
    ms.add_argument("score")
    ms.add_argument("--cut", required=True)
    ms.add_argument("--panel", type=int, default=3)
    ms.add_argument("--model", default="sonnet")
    ms.add_argument("--render", help="render.json to measure (default runs/<score>/<cut>/)")
    ms.add_argument("--text", help="measure the source text instead, split by the score's paragraph ranges")
    ms.set_defaults(fn=measure_cmd)
    sc = sub.add_parser("scope", help="serve a live page of a score's curves")
    sc.add_argument("score")
    sc.add_argument("--port", type=int, default=8796)
    sc.set_defaults(fn=lambda a: __import__("fabula.scope").scope.serve(Path(a.score), a.port))
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()

"""TRIPOD check: do a Claude reader's per-sentence ratings pick out human-annotated turning
points in film synopses (Papalampidi, Keller & Lapata 2019)?

A reader sees a synopsis sentence by sentence (one call per prefix) and rates the newest
sentence: surprise (it contradicts what they expected), shift (it changes what the story is
about or what the protagonist must do) and suspense (tension about what comes next); it also
says whether it recognises the film. Each rating is scored by ROC AUC for separating TP
sentences from the rest, against a position-only baseline built from where TPs fall on
average in the training films. Claude knows many of these films, so this is an upper bound.

    uv run python -m fabula.tripod run --films 20
    uv run python -m fabula.tripod report
"""
from __future__ import annotations

import argparse
import ast
import csv
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .render import claude

DATA = Path("data/tripod/Synopses_and_annotations")
OUT = Path("runs/tripod")
RATINGS = ["surprise", "shift", "suspense"]
SYSTEM = ("You are reading the plot summary of a film for the first time, one sentence at a time. "
          "Judge only from the sentences shown and ordinary expectations about stories.")


def films(split: str) -> list[dict]:
    csv.field_size_limit(10**8)
    seen, out = set(), []
    for row in csv.DictReader(open(DATA / f"TRIPOD_synopses_{split}.csv", newline="")):
        base = re.sub(r"_\d+$", "", row["movie_name"])
        if base in seen:
            continue
        seen.add(base)
        sents = [x.strip() for x in re.findall(r"\[STR_SENT\](.*?)\[END_SENT\]", row["synopsis_segmented"], re.S)]
        tps = [ast.literal_eval(row[f"tp{i}"]) for i in range(1, 6)]
        tps = [[t] if isinstance(t, int) else list(t) for t in tps]
        out.append({"name": base, "sentences": sents, "tps": tps})
    return out


def rate(film: dict, k: int, model: str) -> dict:
    shown = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(film["sentences"][: k + 1]))
    prompt = (f"Plot summary so far:\n{shown}\n\nRate sentence {k + 1}, the newest, from 0 to 1: "
              f"`surprise`, how much it contradicts what you expected; `shift`, how much it changes "
              f"what the story is about or what the main character must now do; `suspense`, how "
              f"tense you are about what happens next. `known`: do you recognise this film?")
    schema = {"type": "object", "properties": {**{r: {"type": "number"} for r in RATINGS},
              "known": {"type": "boolean"}}, "required": [*RATINGS, "known"]}
    return claude(prompt, schema, system=SYSTEM, model=model)


def run(n: int, model: str, workers: int) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    chosen = (films("test") + films("train"))[:n]
    for f in chosen:
        path = OUT / f"{re.sub(r'[^A-Za-z0-9]+', '_', f['name'])}.json"
        if path.exists():
            continue
        with ThreadPoolExecutor(workers) as ex:
            f["ratings"] = list(ex.map(lambda k: rate(f, k, model), range(len(f["sentences"]))))
        path.write_text(json.dumps(f, indent=1))
        print(f"{f['name']}: {len(f['sentences'])} sentences", flush=True)


def auc(pos: list[float], neg: list[float]) -> float:
    wins = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return wins / (len(pos) * len(neg))


def position_prior(exclude: set[str] = frozenset()) -> list[float]:
    """Mean relative position of each TP across training films not being evaluated."""
    means = []
    train = [f for f in films("train") if f["name"] not in exclude]
    for i in range(5):
        xs = [sum(f["tps"][i]) / len(f["tps"][i]) / max(1, len(f["sentences"]) - 1) for f in train if f["tps"][i]]
        means.append(sum(xs) / len(xs))
    return means


def report() -> dict:
    rows = [json.loads(p.read_text()) for p in sorted(OUT.glob("*.json"))]
    prior = position_prior({f["name"] for f in rows})
    pools = {r: ([], []) for r in [*RATINGS, "position", "shift+position"]}
    known = 0
    for f in rows:
        n = len(f["sentences"])
        tp = {i for t in f["tps"] for i in t}
        known += f["ratings"][-1]["known"]
        for k, rt in enumerate(f["ratings"]):
            rel = k / max(1, n - 1)
            pos = 1 - min(abs(rel - p) for p in prior) * 4  # near a typical TP position
            vals = {**{r: rt[r] for r in RATINGS}, "position": pos, "shift+position": rt["shift"] + pos}
            for r, v in vals.items():
                pools[r][0 if k in tp else 1].append(v)
    res = {"films": len(rows), "recognised": known, "prior": prior,
           "auc": {r: auc(p, q) for r, (p, q) in pools.items() if p and q}}
    # TRIPOD-style hit rate: for each TP, take the window of sentences within 0.1 (relative
    # position) of where that TP usually falls, pick the top-rated sentence, and count a hit
    # if it is one of the gold sentences. Position-only picks the sentence nearest the prior.
    hits = {r: 0.0 for r in [*RATINGS, "position", "random in window"]}
    total = 0
    for f in rows:
        n = len(f["sentences"])
        for i, gold in enumerate(f["tps"]):
            win = [k for k in range(n) if abs(k / max(1, n - 1) - prior[i]) <= 0.1]
            if not win or not gold:
                continue
            total += 1
            for r in RATINGS:
                hits[r] += max(win, key=lambda k: (f["ratings"][k][r], -abs(k / max(1, n - 1) - prior[i]))) in gold
            hits["position"] += min(range(n), key=lambda k: abs(k / max(1, n - 1) - prior[i])) in gold
            hits["random in window"] += len(set(win) & set(gold)) / len(win)
    res["hit_rate"] = {r: h / total for r, h in hits.items()}
    print(f"{res['films']} films, reader recognised {known}. TP position prior: "
          + ", ".join(f"{p:.2f}" for p in prior))
    print("ROC AUC for TP sentences vs the rest (0.5 = chance):")
    for r, v in res["auc"].items():
        print(f"  {r:<18}{v:.3f}")
    print("Hit rate: top-rated sentence in each TP's usual window is a gold TP sentence:")
    for r, v in res["hit_rate"].items():
        print(f"  {r:<18}{v:.3f}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser(prog="fabula.tripod")
    sub = ap.add_subparsers(required=True)
    r = sub.add_parser("run")
    r.add_argument("--films", type=int, default=20)
    r.add_argument("--model", default="sonnet")
    r.add_argument("--workers", type=int, default=6)
    r.set_defaults(fn=lambda a: run(a.films, a.model, a.workers))
    sub.add_parser("report").set_defaults(fn=lambda a: report())
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()

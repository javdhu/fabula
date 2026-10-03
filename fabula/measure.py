"""Measure a rendered cut with a panel of first-time viewers and compare against the design.

Each viewer (a fresh model with a temperament) reads the shot list prefix by prefix, plus
a no-shot baseline. First, unprimed, they say what they are asking themselves; those lines
are mapped onto the score's questions (or marked new), and a question counts as on a
viewer's mind only if one of their own lines is about it. Then, in a separate call, they
answer the score's questions: beliefs, and how soon they expect each answered. The panel means go through the same formulas as the design:
surprise is the concern-weighted squared belief step, suspense is the wondering share x
concern x hazard x gini with the hazard read off `soon`, curiosity is wondering share x
stakes x entropy on mysteries, dread is expected harm to liked characters. What viewers say
they are wondering about is clustered against the score's questions to find questions the
render raised that the score doesn't have.
"""
from __future__ import annotations

import json
import math
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from .reader import Params, entropy, gini, read, sqdist
from .render import _truth_or_top, check, claude, view, wonder
from .score import Cut, Question

PERSONAS = [
    "You watch a lot of genre films and like to stay ahead of the plot.",
    "You watch casually and take what you see at face value.",
    "You notice small details and faces, and you are suspicious by nature.",
    "You care most about the characters and how things will turn out for them.",
]
SIGNALS = ["suspense_rate", "surprise", "curiosity", "dread"]
WINDOW = 30.0  # seconds the `soon` question asks about


def _mean(ds: list[dict[str, float]]) -> dict[str, float]:
    return {o: sum(d[o] for d in ds) / len(ds) for o in ds[0]}


def _pearson(a: list[float], b: list[float]) -> float | None:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va < 1e-12 or vb < 1e-12:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


@dataclass
class Measurement:
    cut: Cut
    answers: list[list[dict]]  # [k + 1][viewer]; index 0 is the baseline
    measured: dict[str, list[float]] = field(default_factory=dict)
    designed: dict[str, list[float]] = field(default_factory=dict)
    agreement: dict[str, float | None] = field(default_factory=dict)
    beliefs: dict[str, list[tuple[float, float, float]]] = field(default_factory=dict)  # q -> (design, mean, sd)
    flags: list[str] = field(default_factory=list)
    new_questions: dict[str, list[int]] = field(default_factory=dict)


def measure(cut: Cut, shots: list[dict], *, panel: int = 3, model: str = "sonnet",
            clusterer: str = "opus", workers: int = 6, log=print) -> Measurement:
    r = read(cut)
    n = len(r.rows)
    jobs = [(k, v) for k in range(-1, n) for v in range(panel)]
    log(f"panel of {panel} x {n + 1} prefixes, two calls each ({model}, {workers} at a time)")

    def one(j):
        k, v = j
        persona = PERSONAS[v % len(PERSONAS)]
        a = view(cut, shots, k, model, persona)
        a["said"] = wonder(cut, shots, k, model, persona) if k >= 0 else []
        return a

    with ThreadPoolExecutor(workers) as ex:
        got = list(ex.map(one, jobs))
    answers = [[got[(k + 1) * panel + v] for v in range(panel)] for k in range(-1, n)]
    new = cluster(cut, answers, clusterer, log)
    m = analyse(cut, answers)
    m.new_questions = new
    return m


def analyse(cut: Cut, answers: list[list[dict]]) -> Measurement:
    """Panel answers -> measured signals, agreement, belief traces and flags."""
    r = read(cut)
    m = Measurement(cut, answers)
    panel = len(answers[0])
    qs = cut.story.questions
    chars = {c.name: c for c in cut.story.characters}
    p = Params()

    mean = [{q.id: _mean([a["beliefs"][q.id] for a in panel_k]) for q in qs} for panel_k in answers]
    share = [{q.id: sum(q.id in a["asks"] for a in panel_k) / panel for q in qs} for panel_k in answers]
    soon = [{q.id: sum(a["soon"][q.id] for a in panel_k) / panel for q in qs} for panel_k in answers]

    def concern(q: Question, liking: dict[str, float]) -> float:
        return q.stakes * (p.concern_base + sum(abs(l) * q.spread(chars[c]) / 2 for c, l in liking.items()))

    for name in SIGNALS:
        m.measured[name], m.designed[name] = [], r.series(name)
    for k, row in enumerate(r.rows):
        mu, before, sh = mean[k + 1], mean[k], share[k + 1]
        sus = sur = cur = dread = 0.0
        for q in qs:
            w = concern(q, row.liking)
            sur += w * sqdist(mu[q.id], before[q.id])
            if q.kind == "outcome":
                hazard = -math.log(1 - min(soon[k + 1][q.id], 0.99)) / WINDOW
                sus += sh[q.id] * w * hazard * gini(mu[q.id])
            else:
                cur += sh[q.id] * q.stakes * entropy(mu[q.id])
            if max(mu[q.id].values()) > 0.99:
                continue  # settled: dread is about what might still happen
            for c, l in row.liking.items():
                if l > 0:
                    harm = sum(mu[q.id][o] * max(0.0, -q.fortune.get(o, {}).get(chars[c], 0.0)) for o in q.outcomes)
                    dread += sh[q.id] * q.stakes * l * harm
        for name, v in zip(SIGNALS, (sus, sur, cur, dread)):
            m.measured[name].append(v)
    m.agreement = {s: _pearson(m.designed[s], m.measured[s]) for s in SIGNALS}

    for q in qs:
        trace = []
        for k, row in enumerate(r.rows):
            t = _truth_or_top(q, r.rows[-1].latent[q.id])
            vals = [a["beliefs"][q.id][t] for a in answers[k + 1]]
            mu = sum(vals) / len(vals)
            sd = math.sqrt(sum((x - mu) ** 2 for x in vals) / len(vals))
            trace.append((row.latent[q.id][t], mu, sd))
        m.beliefs[q.id] = trace
        d = [x[0] for x in trace]
        mm = [x[1] for x in trace]
        m.agreement[f"P({q.id})"] = _pearson(d, mm)

    for f in check(r, mean[1:], mean[0]):
        m.flags.append(f"{f.kind}: {f.note}")
    for q in qs:
        early = [k for k, row in enumerate(r.rows) if q.id not in row.beliefs and share[k + 1][q.id] >= 0.5]
        if early:
            raised = next((k for k, row in enumerate(r.rows) if q.id in row.beliefs), None)
            when = f"the design raises it at shot {raised + 1}" if raised is not None else "the design never raises it"
            m.flags.append(f"early: half the panel or more asks '{q.text}' unprompted at shots "
                           f"{', '.join(str(k + 1) for k in early)}; {when}")
    return m


def cluster(cut: Cut, answers: list[list[dict]], clusterer: str, log=print) -> dict[str, list[int]]:
    """Map every line viewers said onto the score's questions. Sets a["asks"] (the question ids a
    viewer raised unprompted) and returns new questions at least half the panel raised at a shot."""
    qs = cut.story.questions
    panel = len(answers[0])
    items = []
    for k, panel_k in enumerate(answers):
        for v, a in enumerate(panel_k):
            a["asks"] = []
            for line in a.get("said", []):
                items.append({"i": len(items), "shot": k, "viewer": v, "text": line})
    if not items:
        return {}
    log(f"mapping {len(items)} viewer questions ({clusterer})")
    qlist = "\n".join(f"- {q.id}: {q.text}" for q in qs)
    out = claude(
        f"A film's design tracks these questions:\n{qlist}\n\nViewers said what they were asking "
        f"themselves (JSON):\n{json.dumps([{x: it[x] for x in ('i', 'text')} for it in items], indent=1)}\n\n"
        f"For each item give the id of the tracked question it is about (the same question in other "
        f"words, or a narrower part of it), or, if none fits, 'new: ' plus a short label. Use the same "
        f"label for the same new question.",
        {"type": "object", "properties": {"items": {"type": "array", "items": {
            "type": "object", "properties": {"i": {"type": "integer"}, "q": {"type": "string"}},
            "required": ["i", "q"]}}}, "required": ["items"]},
        system="You map free-text audience questions onto a list of tracked questions.", model=clusterer)
    ids = {q.id for q in qs}
    new: dict[tuple[str, int], set[int]] = {}
    for x in out["items"]:
        if not 0 <= x["i"] < len(items):
            continue
        it = items[x["i"]]
        a = answers[it["shot"]][it["viewer"]]
        if x["q"] in ids:
            if x["q"] not in a["asks"]:
                a["asks"].append(x["q"])
        elif x["q"].startswith("new"):
            new.setdefault((x["q"].split(":", 1)[-1].strip(), it["shot"]), set()).add(it["viewer"])
    found: dict[str, list[int]] = {}
    for (label, k), viewers in sorted(new.items(), key=lambda kv: kv[0][1]):
        if len(viewers) * 2 >= panel:
            found.setdefault(label, []).append(k)  # k is the 1-based shot (index 0 is the baseline)
    return found


def save(m: Measurement, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "measure.json").write_text(json.dumps({
        "cut": m.cut.name, "answers": m.answers, "measured": m.measured, "designed": m.designed,
        "agreement": m.agreement, "beliefs": m.beliefs, "flags": m.flags, "new_questions": m.new_questions,
    }, indent=1))
    n = len(m.measured["surprise"])
    lines = [f"# {m.cut.story.title}: {m.cut.name}, measured", "",
             f"Panel of {len(m.answers[0])}. Designed / measured per shot.", "",
             "| shot | " + " | ".join(SIGNALS) + " |", "|---|" + "---|" * len(SIGNALS)]
    for k in range(n):
        lines.append(f"| {k + 1} | " + " | ".join(f"{m.designed[s][k]:.3f} / {m.measured[s][k]:.3f}"
                                                   for s in SIGNALS) + " |")
    lines += ["", "P(truth): design / panel mean ± sd", "",
              "| shot | " + " | ".join(m.beliefs) + " |", "|---|" + "---|" * len(m.beliefs)]
    for k in range(n):
        lines.append(f"| {k + 1} | " + " | ".join(f"{t[k][0]:.2f} / {t[k][1]:.2f} ± {t[k][2]:.2f}"
                                                   for t in m.beliefs.values()) + " |")
    fmt = lambda v: "flat" if v is None else f"{v:.2f}"
    lines += ["", "## Agreement (Pearson r over shots)", ""] + [f"- {k}: {fmt(v)}" for k, v in m.agreement.items()]
    lines += ["", "## Flags", ""] + ([f"- {f}" for f in m.flags] or ["- none"])
    lines += ["", "## Questions the panel asks that the score doesn't track", ""]
    lines += [f"- {label} (shots {', '.join(map(str, shots))})" for label, shots in m.new_questions.items()] or ["- none"]
    (folder / "measure.md").write_text("\n".join(lines) + "\n")

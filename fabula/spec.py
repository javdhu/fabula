"""Scores as JSON, for scores written by a model: loaded as data, never executed.

{"title", "characters": [{name, liking}],
 "questions": [{id, text, kind, outcomes, labels: [{outcome, label}], prior: [{outcome, p}],
                naive: [...], truth, stakes, fortune: [{outcome, character, value}], deadline_in}],
 "events": [{id, text, t, witnesses, raises, evidence: [{question, outcome, likelihood}],
             reveals: [{question, outcome}], acts: [{character, morality}], fortune: [{character, delta}]}],
 "beats": [{dur, caption, event, raises, evidence, reveals, mentions, present}]}

Each beat becomes one shot of a cut named "original".
"""
from __future__ import annotations

import json
from pathlib import Path

from .score import Story


def _dist(pairs, key="p"):
    return {x["outcome"]: float(x[key]) for x in pairs} if pairs else None


def _evidence(story, items):
    out = {}
    for x in items or []:
        out.setdefault(story.get(x["question"]), {})[x["outcome"]] = float(x["likelihood"])
    return out


def _reveals(story, items):
    return {story.get(x["question"]): x["outcome"] for x in items or []}


def build(spec: dict) -> Story:
    s = Story(spec["title"])
    for c in spec["characters"]:
        s.character(c["name"], float(c.get("liking", 0.0)))
    for q in spec["questions"]:
        fortune: dict = {}
        for f in q.get("fortune") or []:
            fortune.setdefault(f["outcome"], {})[s.get(f["character"])] = float(f["value"])
        s.question(q["id"], q["text"], tuple(q["outcomes"]), kind=q.get("kind", "outcome"),
                   prior=_dist(q.get("prior")), naive=_dist(q.get("naive")), truth=q.get("truth"),
                   stakes=float(q.get("stakes", 1.0)), fortune=fortune,
                   deadline_in=q.get("deadline_in"),
                   labels={x["outcome"]: x["label"] for x in q.get("labels") or []})
    for e in spec["events"]:
        s.event(e["id"], e["text"], t=float(e["t"]), witnesses=[s.get(n) for n in e.get("witnesses") or []],
                raises=[s.get(q) for q in e.get("raises") or []], evidence=_evidence(s, e.get("evidence")),
                reveals=_reveals(s, e.get("reveals")),
                acts={s.get(a["character"]): float(a["morality"]) for a in e.get("acts") or []},
                fortune={s.get(f["character"]): float(f["delta"]) for f in e.get("fortune") or []})
    cut = s.cut("original")
    cut.source = [tuple(b["paragraphs"]) for b in spec["beats"] if "paragraphs" in b]  # for panels on the text
    for b in spec["beats"]:
        cut.shot(float(b["dur"]), b.get("caption", ""),
                 shows=[s.get(b["event"])] if b.get("event") else (),
                 raises=[s.get(q) for q in b.get("raises") or []], evidence=_evidence(s, b.get("evidence")),
                 reveals=_reveals(s, b.get("reveals")), mentions=[s.get(q) for q in b.get("mentions") or []],
                 present=[s.get(n) for n in b["present"]] if b.get("present") else None)
    return s


def load_spec(path: str | Path) -> Story:
    return build(json.loads(Path(path).read_text()))

"""Same shape, new story. A JSON score is reduced to an abstract skeleton: characters C1..,
questions Q1.. with outcomes a, b, c, events E1.., every number kept (priors, evidence
strengths and directions, fortunes, dispositions, witnesses, beat order and durations) and
every word dropped. Opus invents an original film on that skeleton; the designed curves are
identical by construction. A Sonnet judge then says whether the result reads as a retelling of
a known story. Whether it lands the same way is for render + measure to say.

    uv run python -m fabula.recreate scores/specs/monkeys_paw.opus.json --out scores/specs/new.json
"""
from __future__ import annotations

import argparse
import json
import string
from pathlib import Path

from .render import claude
from .spec import build

SYSTEM = ("You are a screenwriter inventing an original short film from an abstract dramatic "
          "structure. You have never seen the story the structure came from.")

BRIEF = """Invent an original short film that runs on exactly this abstract structure.

Characters C1.. have a starting disposition (how much the audience likes them, -1..1). Questions
Q1.. are what the audience will wonder: kind "outcome" (what will happen) or "mystery" (a hidden
fact), outcomes a, b, c with the audience's belief when the question is raised (`prior`) and
before they'd think to ask (`naive`), the true outcome, stakes, and each outcome's fortune for
characters (-1 terrible .. +1 wonderful). Events E1.. happen in story time `t`, seen by
`witnesses`; their `evidence` makes an outcome more (>1) or less (<1) likely by that factor, or
they `reveal` it; `acts` is how the audience judges a character's act. Beats are the film in
order with durations in seconds; each shows an event or gives the audience a cue.

Write: a title, a one-paragraph premise, a name for each character, each question's wording and
plain labels for its outcomes, one sentence per event, and a caption per beat (at most 15 words).
Everything must fit the numbers: if an event is strong evidence for a terrible outcome for C3, the
audience must read it that way. Make it your own film; avoid stock plots.{extra}

Structure (JSON):
{skeleton}"""

JUDGE = ("Here is a premise and beat outline for a short film. Does it read as a retelling or "
         "close adaptation of an existing, known story (book, film, folk tale, short story)? If "
         "so, name it.\n\n{text}")


def abstract(spec: dict) -> tuple[dict, dict]:
    """Strip every word; return the skeleton and id maps (old -> abstract)."""
    cmap = {c["name"]: f"C{i + 1}" for i, c in enumerate(spec["characters"])}
    qmap = {q["id"]: f"Q{i + 1}" for i, q in enumerate(spec["questions"])}
    omap = {q["id"]: {o: string.ascii_lowercase[j] for j, o in enumerate(q["outcomes"])} for q in spec["questions"]}
    emap = {e["id"]: f"E{i + 1}" for i, e in enumerate(spec["events"])}

    def lik(items):
        return [{"question": qmap[x["question"]], "outcome": omap[x["question"]][x["outcome"]],
                 "likelihood": x["likelihood"]} for x in items or []]

    def rev(items):
        return [{"question": qmap[x["question"]], "outcome": omap[x["question"]][x["outcome"]]} for x in items or []]

    sk = {
        "characters": [{"name": cmap[c["name"]], "liking": c.get("liking", 0)} for c in spec["characters"]],
        "questions": [{
            "id": qmap[q["id"]], "kind": q.get("kind", "outcome"),
            "outcomes": [omap[q["id"]][o] for o in q["outcomes"]],
            "prior": [{"outcome": omap[q["id"]][x["outcome"]], "p": x["p"]} for x in q.get("prior") or []],
            "naive": [{"outcome": omap[q["id"]][x["outcome"]], "p": x["p"]} for x in q.get("naive") or []],
            "truth": omap[q["id"]].get(q.get("truth")), "stakes": q.get("stakes", 1.0),
            "fortune": [{"outcome": omap[q["id"]][f["outcome"]], "character": cmap[f["character"]], "value": f["value"]}
                        for f in q.get("fortune") or []],
            "deadline_in": q.get("deadline_in")} for q in spec["questions"]],
        "events": [{
            "id": emap[e["id"]], "t": e["t"], "witnesses": [cmap[w] for w in e.get("witnesses") or []],
            "raises": [qmap[x] for x in e.get("raises") or []], "evidence": lik(e.get("evidence")),
            "reveals": rev(e.get("reveals")),
            "acts": [{"character": cmap[a["character"]], "morality": a["morality"]} for a in e.get("acts") or []],
            "fortune": [{"character": cmap[f["character"]], "delta": f["delta"]} for f in e.get("fortune") or []]}
            for e in spec["events"]],
        "beats": [{
            "dur": b["dur"], "event": emap.get(b.get("event")) if b.get("event") else None,
            "raises": [qmap[x] for x in b.get("raises") or []], "evidence": lik(b.get("evidence")),
            "reveals": rev(b.get("reveals")), "mentions": [qmap[x] for x in b.get("mentions") or []],
            "present": [cmap[x] for x in b.get("present") or []]} for b in spec["beats"]],
    }
    return sk, {"c": cmap, "q": qmap, "e": emap}


def recreate(spec: dict, model: str = "opus", extra: str = "") -> dict:
    sk, _ = abstract(spec)
    n = len(sk["beats"])
    schema = {"type": "object", "required": ["title", "premise", "characters", "questions", "events", "beats"],
              "properties": {
                  "title": {"type": "string"}, "premise": {"type": "string"},
                  "characters": {"type": "array", "items": {"type": "object", "properties": {
                      "id": {"type": "string"}, "name": {"type": "string"}}, "required": ["id", "name"]}},
                  "questions": {"type": "array", "items": {"type": "object", "properties": {
                      "id": {"type": "string"}, "text": {"type": "string"},
                      "labels": {"type": "array", "items": {"type": "object", "properties": {
                          "outcome": {"type": "string"}, "label": {"type": "string"}},
                          "required": ["outcome", "label"]}}}, "required": ["id", "text", "labels"]}},
                  "events": {"type": "array", "items": {"type": "object", "properties": {
                      "id": {"type": "string"}, "text": {"type": "string"}}, "required": ["id", "text"]}},
                  "beats": {"type": "array", "minItems": n, "maxItems": n, "items": {"type": "string"}}}}
    out = claude(BRIEF.format(extra=(" " + extra) if extra else "", skeleton=json.dumps(sk, indent=1)),
                 schema, system=SYSTEM, model=model, timeout=1800)
    names = {c["id"]: c["name"] for c in out["characters"]}
    qs = {q["id"]: q for q in out["questions"]}
    es = {e["id"]: e["text"] for e in out["events"]}
    rn = lambda xs: [names.get(x, x) for x in xs]
    new = {"title": out["title"], "premise": out["premise"],
           "characters": [{"name": names.get(c["name"], c["name"]), "liking": c["liking"]} for c in sk["characters"]],
           "questions": [], "events": [], "beats": []}
    for q in sk["questions"]:
        w = qs.get(q["id"], {"text": q["id"], "labels": []})
        new["questions"].append({**q, "text": w["text"], "labels": w["labels"],
                                 "fortune": [{**f, "character": names.get(f["character"], f["character"])}
                                             for f in q["fortune"]]})
    for e in sk["events"]:
        new["events"].append({**e, "text": es.get(e["id"], e["id"]), "witnesses": rn(e["witnesses"]),
                              "acts": [{**a, "character": names.get(a["character"], a["character"])} for a in e["acts"]],
                              "fortune": [{**f, "character": names.get(f["character"], f["character"])} for f in e["fortune"]]})
    for b, caption in zip(sk["beats"], out["beats"]):
        new["beats"].append({**b, "caption": caption, "present": rn(b["present"])})
    build(new)  # fails loudly if anything no longer resolves
    return new


def judge(new: dict, model: str = "sonnet") -> dict:
    text = f"{new['title']}\n{new['premise']}\n" + "\n".join(f"{i + 1}. {b['caption']}" for i, b in enumerate(new["beats"]))
    return claude(JUDGE.format(text=text), {"type": "object", "properties": {
        "retelling": {"type": "boolean"}, "of": {"type": "string"}, "why": {"type": "string"}},
        "required": ["retelling", "of", "why"]}, system="You know world literature, film and folklore well.",
        model=model)


def main() -> None:
    ap = argparse.ArgumentParser(prog="fabula.recreate")
    ap.add_argument("spec")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="opus")
    ap.add_argument("--extra", default="", help="anything else the film must or must not be")
    a = ap.parse_args()
    new = recreate(json.loads(Path(a.spec).read_text()), a.model, a.extra)
    new["judge"] = judge(new)
    Path(a.out).write_text(json.dumps(new, indent=1))
    print(f"{a.out}: {new['title']}\n{new['premise']}\njudge: {new['judge']}")


if __name__ == "__main__":
    main()

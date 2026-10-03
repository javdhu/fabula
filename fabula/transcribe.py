"""Transcribe a text into a JSON score: Sonnet (big reading jobs go to Sonnet) reads the story with numbered paragraphs and
writes characters, questions, events and beats (paragraph ranges), in its own words. Beat
durations are reading time (words / 4 per second).

    uv run python -m fabula.transcribe data/gutenberg/monkeys_paw.txt --title "The Monkey's Paw" \
        --out scores/specs/monkeys_paw.json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .render import claude

WPS = 4.0
SYSTEM = ("You are a story analyst building a computational model of a first-time reader. You "
          "describe structure in your own words and never quote the text.")

GUIDE = """Write a score for this story in the JSON format given. The model:
- Questions are what a first-time reader wonders. kind "outcome" = what will happen (drives
  suspense), "mystery" = a hidden fact (drives curiosity). Give 2-4 outcomes with short ids,
  `labels` in plain words, `prior` = the reader's belief once the question is raised, `naive` =
  belief before they'd think to ask, `truth`, `stakes` (0.5-2), and `fortune` (-1..1) per outcome
  for characters it affects. deadline_in: seconds of reading after raising when the reader
  expects the answer, or null.
- Characters: `liking` -1..1 is the reader's starting disposition.
- Events happen in the story world at time t (any consistent unit), seen by `witnesses`. Each
  carries `evidence` as likelihood ratios on outcomes (2 = twice as likely; use 1.5-6), or
  `reveals`. Foreshadowing is evidence on a question the reader hasn't raised yet. `acts`:
  how the reader judges a character's act (-1..1). `fortune`: realized change for a character.
- Beats are the text in reading order, each covering a paragraph range [first, last] (inclusive,
  numbered as given, together covering every paragraph in order). A beat either shows one event
  (`event`) or carries reader-only cues (raises / evidence / reveals / mentions). `present`:
  characters in the scene. `caption`: at most 15 words, your own words.
Model what the reader actually feels: raise questions when the text raises them, not earlier.
Keep it to the questions that matter (3-6) and 10-25 beats."""

LIK = {"type": "array", "items": {"type": "object", "properties": {
    "question": {"type": "string"}, "outcome": {"type": "string"}, "likelihood": {"type": "number"}},
    "required": ["question", "outcome", "likelihood"]}}
REV = {"type": "array", "items": {"type": "object", "properties": {
    "question": {"type": "string"}, "outcome": {"type": "string"}}, "required": ["question", "outcome"]}}
STRS = {"type": "array", "items": {"type": "string"}}
P = {"type": "array", "items": {"type": "object", "properties": {"outcome": {"type": "string"},
     "p": {"type": "number"}}, "required": ["outcome", "p"]}}
SCHEMA = {"type": "object", "required": ["characters", "questions", "events", "beats"], "properties": {
    "characters": {"type": "array", "items": {"type": "object", "properties": {
        "name": {"type": "string"}, "liking": {"type": "number"}}, "required": ["name", "liking"]}},
    "questions": {"type": "array", "items": {"type": "object", "required": [
        "id", "text", "kind", "outcomes", "labels", "prior", "naive", "truth", "stakes", "fortune"], "properties": {
        "id": {"type": "string"}, "text": {"type": "string"}, "kind": {"enum": ["outcome", "mystery"]},
        "outcomes": STRS, "labels": {"type": "array", "items": {"type": "object", "properties": {
            "outcome": {"type": "string"}, "label": {"type": "string"}}, "required": ["outcome", "label"]}},
        "prior": P, "naive": P, "truth": {"type": "string"}, "stakes": {"type": "number"},
        "fortune": {"type": "array", "items": {"type": "object", "properties": {
            "outcome": {"type": "string"}, "character": {"type": "string"}, "value": {"type": "number"}},
            "required": ["outcome", "character", "value"]}},
        "deadline_in": {"type": ["number", "null"]}}}},
    "events": {"type": "array", "items": {"type": "object", "required": ["id", "text", "t", "witnesses"], "properties": {
        "id": {"type": "string"}, "text": {"type": "string"}, "t": {"type": "number"}, "witnesses": STRS,
        "raises": STRS, "evidence": LIK, "reveals": REV,
        "acts": {"type": "array", "items": {"type": "object", "properties": {
            "character": {"type": "string"}, "morality": {"type": "number"}}, "required": ["character", "morality"]}},
        "fortune": {"type": "array", "items": {"type": "object", "properties": {
            "character": {"type": "string"}, "delta": {"type": "number"}}, "required": ["character", "delta"]}}}}},
    "beats": {"type": "array", "items": {"type": "object", "required": ["paragraphs", "caption"], "properties": {
        "paragraphs": {"type": "array", "items": {"type": "integer"}, "minItems": 2, "maxItems": 2},
        "caption": {"type": "string"}, "event": {"type": ["string", "null"]}, "raises": STRS,
        "evidence": LIK, "reveals": REV, "mentions": STRS, "present": STRS}}}}}


def paragraphs(text: str) -> list[str]:
    body = text
    m = re.search(r"\*\*\* START OF.*?\*\*\*(.*)\*\*\* END OF", text, re.S)
    if m:
        body = m.group(1)
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", body)]
    return [p for p in paras if p and not p.startswith("[Illustration")]


def transcribe(paras: list[str], title: str, model: str = "sonnet") -> dict:
    numbered = "\n\n".join(f"[{i}] {p}" for i, p in enumerate(paras))
    spec = claude(f"{GUIDE}\n\nTitle: {title}\n\nThe story, paragraphs numbered:\n\n{numbered}",
                  SCHEMA, system=SYSTEM, model=model, timeout=1800)
    spec["title"] = title
    for b in spec["beats"]:
        a, z = b["paragraphs"]
        b["dur"] = round(max(2.0, sum(len(p.split()) for p in paras[a:z + 1]) / WPS), 1)
    return spec


def main() -> None:
    ap = argparse.ArgumentParser(prog="fabula.transcribe")
    ap.add_argument("text")
    ap.add_argument("--title", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="sonnet")
    a = ap.parse_args()
    paras = paragraphs(Path(a.text).read_text())
    spec = transcribe(paras, a.title, a.model)
    Path(a.out).write_text(json.dumps(spec, indent=1))
    print(f"{a.out}: {len(spec['questions'])} questions, {len(spec['events'])} events, {len(spec['beats'])} beats "
          f"over {len(paras)} paragraphs")


if __name__ == "__main__":
    main()

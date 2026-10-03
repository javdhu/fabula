"""Render a cut to a shot list with claude -p, then check it with a viewer probe.

Each shot gets a disclosure contract from the reading: what the viewer sees, which beliefs
move and how far, what must stay hidden. A writer turns contracts into shots. A probe (a
fresh model per shot prefix, seeing only what is on screen) says what a first-time viewer
believes after each shot; where it runs ahead of the design, that shot leaks.
"""
from __future__ import annotations

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from .reader import Reading, read
from .score import Cut, Question

CACHE = Path.home() / ".cache" / "fabula"
LEAN = ["--setting-sources", "local", "--strict-mcp-config", "--disable-slash-commands", "--tools", "",
        "--no-session-persistence", "--output-format", "json"]
VISIBLE = ("framing", "action", "dialogue", "sound", "onscreen_text")


def claude(prompt: str, schema: dict, *, system: str, model: str, timeout: int = 900) -> dict:
    """One headless call on the subscription, with no tools and almost no ambient context."""
    CACHE.mkdir(parents=True, exist_ok=True)
    cmd = ["claude", "-p", prompt, "--model", model, "--system-prompt", system,
           "--json-schema", json.dumps(schema), *LEAN]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=CACHE,
                         stdin=subprocess.DEVNULL)
    try:
        d = json.loads(out.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"claude -p: {out.stdout[-400:]} {out.stderr[-400:]}")
    if d.get("is_error") or "structured_output" not in d:
        raise RuntimeError(f"claude -p: {str(d.get('result'))[:400]}")
    return d["structured_output"]


def _truth_or_top(q: Question, belief: dict) -> str:
    return q.truth or max(belief, key=belief.get)


def _level(v: float, top: float) -> str:
    if top <= 1e-9 or v <= top * 0.15:
        return "none"
    return "low" if v < top * 0.45 else "medium" if v < top * 0.8 else "high"


def contracts(r: Reading) -> list[dict]:
    story = r.cut.story
    tops = {k: max(r.series(k), default=0.0) for k in ("suspense_rate", "dread", "irony", "curiosity")}
    out = []
    for i, (shot, row) in enumerate(zip(r.cut.shots, r.rows)):
        prev = r.rows[i - 1] if i else None
        raised_before = set(prev.beliefs) if prev else set()
        c: dict = {"shot": i + 1, "seconds": round(row.t1 - row.t0, 1), "caption": row.text,
                   "on_screen": list(row.present), "events_shown": [e.text for e in shot.shows]}
        if not shot.shows:
            c["kind"] = "viewer-only cue or hold: no new plot event happens on screen"
        c["raises"] = [q.text for q in story.questions if q.id in row.beliefs and q.id not in raised_before]
        moves, keep = [], []
        for q in story.questions:
            now = row.latent[q.id]
            before = prev.latent[q.id] if prev else (q.naive if q.id not in row.beliefs else q.prior)
            t = _truth_or_top(q, now)
            resolved = now[t] > 1 - 1e-9
            if q.id in row.beliefs and abs(now[t] - before[t]) > 0.05:
                moves.append(f"{q.text} Viewer's belief in '{q.label(t)}' goes {before[t]:.0%} -> {now[t]:.0%}.")
            if not resolved:
                if q.id in row.beliefs:
                    keep.append(f"{q.text} Do not settle it. Belief in '{q.label(t)}' should be about {now[t]:.0%}.")
                else:
                    keep.append(f"The viewer must not yet wonder: {q.text} (the answer is '{q.label(t)}'). "
                                f"Any cue toward it must read as innocent now.")
        c["belief_moves"] = moves
        c["keep_hidden"] = keep
        c["feel"] = {k.replace("_rate", ""): _level(row.signals[k], tops[k]) for k in tops}
        c["surprise"] = _level(row.signals["surprise"], max(r.series("surprise"), default=0.0))
        out.append(c)
    return out


def bible(cut: Cut) -> str:
    s = cut.story
    chars = "\n".join(f"- {c.name}" + (f" (the viewer should like them)" if c.liking > 0.2 else "")
                      for c in s.characters)
    qs = "\n".join(f"- {q.id}: {q.text} Outcomes: {', '.join(q.label(o) for o in q.outcomes)}. "
                   f"Truth: {q.label(q.truth) if q.truth else 'open'}." for q in s.questions)
    events = "\n".join(f"- t={e.t:g}s: {e.text} (witnessed by {', '.join(c.name for c in e.witnesses) or 'no one'})"
                       for e in sorted(s.events, key=lambda e: e.t))
    return f"Title: {s.title}\n\nCharacters:\n{chars}\n\nQuestions:\n{qs}\n\nWhat really happens, in order:\n{events}"


WRITER_SYSTEM = (
    "You are a film director writing a shooting script shot by shot. You know the whole story; "
    "the viewer doesn't. Each shot comes with a contract: what the viewer may learn and what must "
    "stay hidden. Honour it exactly. Write what the camera sees and the microphone hears, concretely, "
    "in present tense. Dialogue is sparse and spoken by characters on screen. No camera cliches, no "
    "commentary, no explaining the plot. Keep each shot playable in its seconds.")

SHOT_SCHEMA = {
    "type": "object",
    "properties": {
        "shot": {"type": "integer"},
        "framing": {"type": "string", "description": "shot size, angle, lens, movement"},
        "action": {"type": "string", "description": "what happens in frame"},
        "dialogue": {"type": "string", "description": "lines as NAME: line, or empty"},
        "sound": {"type": "string"},
        "onscreen_text": {"type": "string", "description": "titles or captions, or empty"},
    },
    "required": ["shot", "framing", "action", "dialogue", "sound", "onscreen_text"],
}


def write(cut: Cut, cons: list[dict], model: str) -> list[dict]:
    prompt = (f"{bible(cut)}\n\nThe cut, shot by shot, with contracts (JSON):\n{json.dumps(cons, indent=1)}\n\n"
              f"Write exactly {len(cons)} shots, one per contract, in order.")
    schema = {"type": "object", "properties": {"shots": {"type": "array", "items": SHOT_SCHEMA,
              "minItems": len(cons), "maxItems": len(cons)}}, "required": ["shots"]}
    return claude(prompt, schema, system=WRITER_SYSTEM, model=model)["shots"]


def rewrite(cut: Cut, cons: list[dict], shots: list[dict], k: int, note: str, model: str) -> dict:
    prompt = (f"{bible(cut)}\n\nContracts (JSON):\n{json.dumps(cons, indent=1)}\n\n"
              f"Current shots (JSON):\n{json.dumps(shots, indent=1)}\n\n"
              f"Shot {k + 1} breaks its contract. A first-time viewer probe reports: {note}\n"
              f"Rewrite shot {k + 1} only, keeping its events and its job, so the viewer no longer "
              f"concludes this. Return that one shot.")
    return claude(prompt, SHOT_SCHEMA, system=WRITER_SYSTEM, model=model)


PROBE_SYSTEM = (
    "You are meeting a story for the first time, as a film's shots or a text's passages. You are "
    "shown only what you have seen or read so far. Report what you believe right now, as probabilities, using only what is on "
    "screen and ordinary expectations about films. Don't guess at twists you have no grounds for.")


def _seen(cut: Cut, shots: list[dict], k: int) -> str:
    seen = [{f: s[f] for f in VISIBLE if s.get(f)} for s in shots[: k + 1]]
    return (f"Shots so far (JSON):\n{json.dumps(seen, indent=1)}" if seen else
            f"You are about to watch a short film called '{cut.story.title}'. You haven't seen anything yet.")


def view(cut: Cut, shots: list[dict], k: int, model: str, persona: str = "") -> dict:
    """One viewer after shots 0..k (k = -1: nothing seen yet), answering the score's questions:
    beliefs per question and `soon`, the chance each is answered in the next 30 s. Being asked
    primes; use wonder() for what is actually on the viewer's mind."""
    qs = cut.story.questions
    ask = "\n".join(f"- {q.id}: {q.text} Options: " + "; ".join(f"{o} = {q.label(o)}" for o in q.outcomes)
                    for q in qs)
    prompt = (f"{_seen(cut, shots, k)}\n\nFor each question: a probability for each option (they sum "
              f"to 1, keyed by the option's short name; if the film hasn't made you think about it, what "
              f"you'd assume by default), and `soon`, the chance the film answers it in the next 30 "
              f"seconds.\n{ask}")
    props = {q.id: {"type": "object", "properties": {
        "p": {"type": "object", "properties": {o: {"type": "number"} for o in q.outcomes},
              "required": list(q.outcomes)},
        "soon": {"type": "number"}}, "required": ["p", "soon"]} for q in qs}
    out = claude(prompt, {"type": "object", "properties": props, "required": [q.id for q in qs]},
                 system=PROBE_SYSTEM + (" " + persona if persona else ""), model=model)
    res = {"beliefs": {}, "soon": {}}
    for q in qs:
        d = {o: max(0.0, float(out[q.id]["p"].get(o, 0.0))) for o in q.outcomes}
        t = sum(d.values()) or 1.0
        res["beliefs"][q.id] = {o: v / t for o, v in d.items()}
        res["soon"][q.id] = min(1.0, max(0.0, float(out[q.id]["soon"])))
    return res


def wonder(cut: Cut, shots: list[dict], k: int, model: str, persona: str = "") -> list[str]:
    """Unprimed: what is this viewer asking themselves after shot k, in their own words."""
    out = claude(f"{_seen(cut, shots, k)}\n\nWhat questions is the film making you ask right now? "
                 f"Up to three, most pressing first, each one short line.",
                 {"type": "object", "properties": {"questions": {"type": "array", "items": {"type": "string"},
                  "maxItems": 3}}, "required": ["questions"]},
                 system=PROBE_SYSTEM + (" " + persona if persona else ""), model=model)
    return [x for x in out["questions"] if x.strip()][:3]


def probe(cut: Cut, shots: list[dict], k: int, model: str) -> dict[str, dict[str, float]]:
    """Beliefs only. k = -1 is the no-shot baseline that per-shot blame starts from."""
    return view(cut, shots, k, model)["beliefs"]


@dataclass
class Flag:
    shot: int
    question: str
    kind: str  # "leak": viewer ahead of design; "unclear": a designed reveal didn't land
    designed: float
    probed: float
    note: str


@dataclass
class Render:
    cut: Cut
    contracts: list[dict]
    shots: list[dict]
    baseline: dict = field(default_factory=dict)
    probes: list[dict] = field(default_factory=list)
    flags: list[Flag] = field(default_factory=list)
    repairs: list[str] = field(default_factory=list)


def check(r: Reading, probes: list[dict], baseline: dict | None = None, leak: float = 0.25) -> list[Flag]:
    """Leak: shot k moved the viewer toward a truth the design keeps open by `leak` more than
    the design moved them, and left them `leak` ahead of it. Judging each shot's own step
    (from the previous probe, or the no-shot baseline) blames the shot that did it and
    ignores genre priors and the priming of being asked. Unclear: the design has settled a
    question but the viewer is under 70% on the answer."""
    flags = []
    qs = r.cut.story.questions
    prev_p = baseline or {q.id: dict(q.naive) for q in qs}
    prev_d = {q.id: dict(q.naive) for q in qs}
    for k, (row, pr) in enumerate(zip(r.rows, probes)):
        for q in qs:
            design = row.latent[q.id]
            t = _truth_or_top(q, design)
            d, p = design[t], pr[q.id][t]
            what = f"'{q.label(t)}' for '{q.text}'"
            if d > 1 - 1e-9:
                if p < 0.7:
                    flags.append(Flag(k, q.id, "unclear", d, p, f"after shot {k + 1} the viewer puts only "
                                      f"{p:.0%} on {what}, but the design has settled it"))
            elif (p - prev_p[q.id][t]) - (d - prev_d[q.id][t]) > leak and p - d > leak:
                flags.append(Flag(k, q.id, "leak", d, p, f"shot {k + 1} moves the viewer "
                                  f"{prev_p[q.id][t]:.0%} -> {p:.0%} on {what}; the design moves "
                                  f"{prev_d[q.id][t]:.0%} -> {d:.0%}"))
        prev_p, prev_d = pr, row.latent
    return flags


def render(cut: Cut, *, writer: str = "opus", prober: str = "sonnet", do_probe: bool = True,
           repairs: int = 1, workers: int = 4, log=print) -> Render:
    r = read(cut)
    cons = contracts(r)
    log(f"writing {len(cons)} shots ({writer})")
    out = Render(cut, cons, write(cut, cons, writer))
    if not do_probe:
        return out

    def run_probes(start: int) -> None:
        log(f"probing shots {start + 1}-{len(cons)} ({prober}, {workers} at a time)")
        with ThreadPoolExecutor(workers) as ex:
            fresh = list(ex.map(lambda k: probe(cut, out.shots, k, prober), range(start, len(cons))))
        out.probes[start:] = fresh

    log("baseline probe")
    out.baseline = probe(cut, out.shots, -1, prober)
    run_probes(0)
    out.flags = check(r, out.probes, out.baseline)
    for _ in range(repairs):
        firsts = {}
        for f in out.flags:
            firsts.setdefault(f.question, f)
        if not firsts:
            break
        k = min(f.shot for f in firsts.values())
        notes = "; ".join(f.note for f in firsts.values() if f.shot == k)
        log(f"repairing shot {k + 1}: {notes}")
        fixed = rewrite(cut, cons, out.shots, k, notes, writer)
        fixed["shot"] = k + 1
        out.shots[k] = fixed
        out.repairs.append(f"shot {k + 1}: {notes}")
        run_probes(k)
        out.flags = check(r, out.probes, out.baseline)
    return out


def save(res: Render, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    cut, r = res.cut, read(res.cut)
    (folder / "render.json").write_text(json.dumps({
        "story": cut.story.title, "cut": cut.name, "contracts": res.contracts, "shots": res.shots,
        "baseline": res.baseline, "probes": res.probes, "flags": [f.__dict__ for f in res.flags], "repairs": res.repairs}, indent=1))
    lines = [f"# {cut.story.title}: {cut.name} ({cut.runtime:.0f} s)", ""]
    for row, s in zip(r.rows, res.shots):
        m0, s0 = divmod(int(row.t0), 60)
        lines += [f"**{s['shot']}.** {m0}:{s0:02d}, {row.t1 - row.t0:.0f} s. {s['framing']}", "",
                  s["action"], ""]
        if s.get("dialogue"):
            lines += [s["dialogue"], ""]
        if s.get("sound"):
            lines += [f"Sound: {s['sound']}", ""]
        if s.get("onscreen_text"):
            lines += [f"On screen: {s['onscreen_text']}", ""]
    if res.probes:
        qs = cut.story.questions
        lines += ["## Viewer probe", "",
                  "P(truth) after each shot, designed / probed. Row 0: naive / baseline probe.", "",
                  "| shot | " + " | ".join(q.id for q in qs) + " |",
                  "|---|" + "---|" * len(qs)]
        if res.baseline:
            cells = []
            for q in qs:
                t = _truth_or_top(q, r.rows[-1].latent[q.id])
                cells.append(f"{q.naive[t]:.2f} / {res.baseline[q.id][t]:.2f}")
            lines.append("| 0 | " + " | ".join(cells) + " |")
        for k, (row, pr) in enumerate(zip(r.rows, res.probes)):
            cells = []
            for q in qs:
                t = _truth_or_top(q, row.latent[q.id])
                cells.append(f"{row.latent[q.id][t]:.2f} / {pr[q.id][t]:.2f}")
            lines.append(f"| {k + 1} | " + " | ".join(cells) + " |")
        lines += ["", "## Flags", ""] + ([f"- {f.kind}: {f.note}" for f in res.flags] or ["- none"])
        if res.repairs:
            lines += ["", "## Repairs", ""] + [f"- {x}" for x in res.repairs]
    (folder / "shotlist.md").write_text("\n".join(lines) + "\n")

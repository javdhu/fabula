"""Scores. A Story holds the fabula: characters, open questions and events with the
characters who witness them. A Cut is one syuzhet of that fabula: shots in screen
order, each with a duration and the events the camera shows the viewer.

Probabilities are dicts outcome -> p. A float is shorthand for P(first outcome) on a
binary question. Evidence is a dict outcome -> likelihood; missing outcomes get 1.
"""
from __future__ import annotations

from dataclasses import dataclass, field


Dist = dict[str, float]


@dataclass(eq=False)
class Character:
    name: str
    liking: float = 0.0  # viewer's starting disposition, -1..1

    def __repr__(self) -> str:
        return self.name


@dataclass(eq=False)
class Question:
    id: str
    text: str
    outcomes: tuple[str, ...]
    kind: str  # "outcome" (what will happen: suspense) or "mystery" (hidden fact: curiosity)
    prior: Dist  # belief once the question is raised
    naive: Dist  # belief of someone who hasn't thought to ask it
    truth: str | None
    stakes: float
    fortune: dict[str, dict[Character, float]]  # outcome -> character -> fortune
    deadline_in: float | None  # screen seconds after raising when the viewer expects the answer
    labels: dict[str, str] = field(default_factory=dict)  # outcome -> plain words, for writers and probes

    def label(self, o: str) -> str:
        return self.labels.get(o, o)

    def __repr__(self) -> str:
        return self.id

    def spread(self, c: Character) -> float:
        vals = [self.fortune.get(o, {}).get(c, 0.0) for o in self.outcomes]
        return max(vals) - min(vals)


@dataclass(eq=False)
class Event:
    id: str
    text: str
    t: float  # fabula time, seconds
    witnesses: tuple[Character, ...] = ()
    raises: tuple[Question, ...] = ()
    evidence: dict[Question, Dist] = field(default_factory=dict)
    acts: dict[Character, float] = field(default_factory=dict)  # morality of the act, -1..1
    fortune: dict[Character, float] = field(default_factory=dict)  # realized change

    def __repr__(self) -> str:
        return self.id


@dataclass(eq=False)
class Shot:
    dur: float
    text: str = ""
    shows: tuple[Event, ...] = ()
    raises: tuple[Question, ...] = ()
    evidence: dict[Question, Dist] = field(default_factory=dict)  # viewer-only cues
    mentions: tuple[Question, ...] = ()
    present: tuple[Character, ...] | None = None  # None: witnesses of shown events, else carry over


def _dist(q_outcomes: tuple[str, ...], d: Dist | float | None) -> Dist:
    if d is None:
        return {o: 1.0 / len(q_outcomes) for o in q_outcomes}
    if isinstance(d, (int, float)):
        if len(q_outcomes) != 2:
            raise ValueError("float shorthand only for binary questions")
        return {q_outcomes[0]: float(d), q_outcomes[1]: 1.0 - float(d)}
    unknown = set(d) - set(q_outcomes)
    if unknown:
        raise ValueError(f"unknown outcomes {unknown}")
    total = sum(d.values())
    return {o: d.get(o, 0.0) / total for o in q_outcomes}


def _evidence(evidence: dict | None, reveals: dict | None) -> dict[Question, Dist]:
    ev: dict[Question, Dist] = {}
    for q, lik in (evidence or {}).items():
        unknown = set(lik) - set(q.outcomes)
        if unknown:
            raise ValueError(f"{q.id}: unknown outcomes {unknown}")
        ev[q] = {o: float(lik.get(o, 1.0)) for o in q.outcomes}
    for q, outcome in (reveals or {}).items():
        if outcome not in q.outcomes:
            raise ValueError(f"{q.id}: unknown outcome {outcome}")
        if q.truth is not None and outcome != q.truth:
            raise ValueError(f"{q.id}: reveals {outcome} but truth is {q.truth}")
        ev[q] = {o: 1.0 if o == outcome else 0.0 for o in q.outcomes}
    return ev


class Story:
    def __init__(self, title: str):
        self.title = title
        self.characters: list[Character] = []
        self.questions: list[Question] = []
        self.events: list[Event] = []
        self.cuts: list[Cut] = []

    def get(self, id: str):
        """A character, question or event by name or id."""
        for x in (*self.characters, *self.questions, *self.events):
            if getattr(x, "id", getattr(x, "name", None)) == id:
                return x
        raise KeyError(id)

    def character(self, name: str, liking: float = 0.0) -> Character:
        c = Character(name, liking)
        self.characters.append(c)
        return c

    def question(self, id: str, text: str, outcomes=("yes", "no"), *, kind="outcome",
                 prior=None, naive=None, truth=None, stakes=1.0, fortune=None,
                 deadline_in=None, labels=None) -> Question:
        if kind not in ("outcome", "mystery"):
            raise ValueError("kind is 'outcome' or 'mystery'")
        outcomes = tuple(outcomes)
        p = _dist(outcomes, prior)
        q = Question(id, text, outcomes, kind, p, _dist(outcomes, naive) if naive is not None else dict(p),
                     truth, stakes, fortune or {}, deadline_in, labels or {})
        self.questions.append(q)
        return q

    def event(self, id: str, text: str, *, t: float | None = None, witnesses=(), raises=(),
              evidence=None, reveals=None, acts=None, fortune=None) -> Event:
        """t defaults to one second after the latest event."""
        if t is None:
            t = max((e.t for e in self.events), default=-1.0) + 1.0
        e = Event(id, text, t, tuple(witnesses), tuple(raises), _evidence(evidence, reveals),
                  acts or {}, fortune or {})
        self.events.append(e)
        return e

    def cut(self, name: str) -> Cut:
        c = Cut(self, name)
        self.cuts.append(c)
        return c


class Cut:
    def __init__(self, story: Story, name: str):
        self.story = story
        self.name = name
        self.shots: list[Shot] = []
        self.targets: dict = {}  # signal name -> Env

    def target(self, signal: str, env) -> Cut:
        self.targets[signal] = env
        return self

    def shot(self, dur: float, text: str = "", *, shows=(), raises=(), evidence=None,
             reveals=None, mentions=(), present=None) -> Cut:
        if isinstance(shows, Event):
            shows = (shows,)
        self.shots.append(Shot(float(dur), text, tuple(shows), tuple(raises),
                               _evidence(evidence, reveals), tuple(mentions),
                               tuple(present) if present is not None else None))
        return self

    # Moves: shots named for what they do to the viewer.

    def show(self, *events: Event, dur: float, prefix: str = "") -> Cut:
        """One shot per event, captioned with the event's text."""
        for e in events:
            self.shot(dur, prefix + e.text, shows=e)
        return self

    def hold(self, dur: float, text: str = "", *, present=None, mentions=()) -> Cut:
        """Time passes. Open outcome questions keep building suspense."""
        return self.shot(dur, text, present=present, mentions=mentions)

    def hint(self, q: Question, outcome: str, strength: float = 2.0, dur: float = 4.0,
             text: str = "") -> Cut:
        """A viewer-only cue toward an outcome. On an unraised question it is a plant:
        it sits silently until the question is raised."""
        return self.shot(dur, text or f"Hint: {q.id} -> {outcome}", evidence={q: {outcome: strength}})

    def mislead(self, q: Question, outcome: str, strength: float = 4.0, dur: float = 6.0,
                text: str = "") -> Cut:
        """A red herring: evidence toward an outcome that isn't the truth."""
        if q.truth is not None and outcome == q.truth:
            raise ValueError(f"{q.id}: {outcome} is the truth, use hint")
        return self.shot(dur, text or f"Red herring: {q.id} -> {outcome}", evidence={q: {outcome: strength}},
                         raises=(q,))

    def reveal(self, q: Question, dur: float = 6.0, text: str = "", outcome: str | None = None) -> Cut:
        outcome = outcome or q.truth
        if outcome is None:
            raise ValueError(f"{q.id}: no truth to reveal")
        return self.shot(dur, text or f"Reveal: {q.id} = {outcome}", raises=(q,), reveals={q: outcome})

    @property
    def runtime(self) -> float:
        return sum(s.dur for s in self.shots)

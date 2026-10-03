"""The viewer model. Reads a Cut shot by shot and emits one row of signals per shot.
Formulas and sources are in docs/SIGNALS.md.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .env import fit
from .score import Character, Cut, Dist, Event, Question

EPS = 1e-9


@dataclass
class Params:
    hazard_floor: float = 2.0  # s; the viewer's expected wait never drops below this
    salience_half_life: float = 90.0  # s; an untouched mystery fades from mind
    liking_rate: float = 0.35  # how far one witnessed act moves disposition
    concern_base: float = 0.2  # concern for a question no liked character has a stake in
    irony_unconcerned: float = 0.3  # weight of irony on questions that don't touch the character


def _posterior(q: Question, aware: bool, liks) -> Dist:
    base = q.prior if aware else q.naive
    raw = dict(base)
    for lik in liks:
        for o in q.outcomes:
            raw[o] *= lik[o]
    total = sum(raw.values())
    if total <= 0:
        raise ValueError(f"{q.id}: evidence rules out every outcome")
    return {o: v / total for o, v in raw.items()}


class Mind:
    """Beliefs of one agent: per question a base (naive until raised, then prior) times
    every likelihood seen. Observations are kept by source (event id or viewer cue) so two
    minds can be pooled without counting a shared observation twice."""

    def __init__(self, questions: list[Question]):
        self.aware: set[Question] = set()
        self.obs: dict[Question, dict[str, Dist]] = {q: {} for q in questions}

    def belief(self, q: Question) -> Dist:
        return _posterior(q, q in self.aware, self.obs[q].values())

    def pooled(self, other: Mind, q: Question) -> Dist:
        """What either mind would believe knowing everything both have seen."""
        seen = {**self.obs[q], **other.obs[q]}
        return _posterior(q, q in self.aware or q in other.aware, seen.values())

    def raise_(self, q: Question) -> None:
        self.aware.add(q)

    def observe(self, q: Question, lik: Dist, source: str) -> None:
        self.obs[q][source] = lik

    def resolved(self, q: Question) -> bool:
        return max(self.belief(q).values()) > 1 - EPS

    def copy(self) -> Mind:
        m = Mind([])
        m.aware = set(self.aware)
        m.obs = {q: dict(d) for q, d in self.obs.items()}
        return m


def gini(p: Dist) -> float:
    return 1.0 - sum(v * v for v in p.values())


def sqdist(a: Dist, b: Dist) -> float:
    return sum((a[o] - b[o]) ** 2 for o in a)


def kl(post: Dist, prior: Dist) -> float:
    return sum(p * math.log(p / max(prior[o], 1e-6)) for o, p in post.items() if p > 0)


def tv(a: Dist, b: Dist) -> float:
    return 0.5 * sum(abs(a[o] - b[o]) for o in a)


def entropy(p: Dist) -> float:
    h = -sum(v * math.log(v) for v in p.values() if v > 0)
    return h / math.log(len(p)) if len(p) > 1 else 0.0


def resolve_prob(t0: float, t1: float, due: float, floor: float) -> float:
    """P(answer arrives in [t0, t1]) under hazard h(t) = 1 / max(due - t, floor)."""
    switch = due - floor
    integral = 0.0
    if t0 < switch:
        b = min(t1, switch)
        integral += math.log((due - t0) / (due - b))
    if t1 > max(t0, switch):
        integral += (t1 - max(t0, switch)) / floor
    return 1.0 - math.exp(-integral)


def mean_salience(t0: float, t1: float, touched: float, half_life: float) -> float:
    k = math.log(2) / half_life
    s0, s1 = math.exp(-k * (t0 - touched)), math.exp(-k * (t1 - touched))
    return (s0 - s1) / (k * (t1 - t0)) if t1 > t0 else s0


@dataclass
class Row:
    i: int
    t0: float
    t1: float
    text: str
    signals: dict[str, float]
    beliefs: dict[str, Dist]  # viewer beliefs on raised questions during the shot
    liking: dict[str, float]
    pending: list[tuple[float, float]] = field(default_factory=list)  # (due, concern * gini) per open outcome
    latent: dict[str, Dist] = field(default_factory=dict)  # every question, raised or not
    present: tuple[str, ...] = ()


@dataclass
class Reading:
    cut: Cut
    rows: list[Row] = field(default_factory=list)

    def series(self, name: str) -> list[float]:
        return [r.signals[name] for r in self.rows]

    def value_at(self, name: str, t: float) -> float:
        if name == "suspense_rate":
            return self.suspense_at(t)
        for r in self.rows:
            if r.t0 <= t < r.t1:
                return r.signals[name]
        return self.rows[-1].signals[name] if self.rows else 0.0

    def sample(self, name: str, n: int = 200) -> list[float]:
        end = self.cut.runtime
        return [self.value_at(name, end * i / (n - 1) * (1 - 1e-9)) for i in range(n)]

    def fits(self) -> dict[str, dict[str, float]]:
        return {sig: fit(env, self.sample(sig)) for sig, env in self.cut.targets.items()}

    def suspense_at(self, t: float, floor: float = Params.hazard_floor) -> float:
        """Instantaneous suspense rate: sum of hazard * concern * gini over open outcomes."""
        for r in self.rows:
            if r.t0 <= t < r.t1:
                return sum(w / max(due - t, floor) for due, w in r.pending)
        return 0.0

    def summary(self) -> dict[str, float]:
        s = lambda n: self.series(n)
        durs = [r.t1 - r.t0 for r in self.rows]
        mean = lambda n: sum(v * d for v, d in zip(s(n), durs)) / max(sum(durs), EPS)
        return {
            "runtime": self.cut.runtime,
            "suspense_total": sum(s("suspense")),
            "suspense_peak_rate": max(s("suspense_rate"), default=0.0),
            "surprise_total": sum(s("surprise")),
            "surprise_peak": max(s("surprise"), default=0.0),
            "curiosity_mean": mean("curiosity"),
            "irony_mean": mean("irony"),
            "secret_mean": mean("secret"),
            "dread_mean": mean("dread"),
            "fortune_end": s("fortune")[-1] if self.rows else 0.0,
        }


def _character_minds(cut: Cut) -> dict[Event | None, dict[Character, Mind]]:
    story = cut.story
    minds = {c: Mind(story.questions) for c in story.characters}
    snaps: dict[Event | None, dict[Character, Mind]] = {None: {c: m.copy() for c, m in minds.items()}}
    for e in sorted(story.events, key=lambda e: e.t):
        for c in e.witnesses:
            for q in e.raises:
                minds[c].raise_(q)
            for q, lik in e.evidence.items():
                minds[c].observe(q, lik, e.id)
        snaps[e] = {c: m.copy() for c, m in minds.items()}
    return snaps


def read(cut: Cut, params: Params | None = None) -> Reading:
    p = params or Params()
    story = cut.story
    viewer = Mind(story.questions)
    liking = {c: c.liking for c in story.characters}
    realized = {c: 0.0 for c in story.characters}
    raised_at: dict[Question, float] = {}
    touched: dict[Question, float] = {}
    snaps = _character_minds(cut)
    now: Event | None = None
    present: tuple[Character, ...] = ()
    runtime = cut.runtime
    out = Reading(cut)

    def concern(q: Question) -> float:
        return q.stakes * (p.concern_base + sum(abs(liking[c]) * q.spread(c) / 2 for c in story.characters))

    t = 0.0
    for i, shot in enumerate(cut.shots):
        t0, t1 = t, t + shot.dur
        before = {q: viewer.belief(q) for q in story.questions}

        def raise_(q: Question) -> None:
            if q not in viewer.aware:
                viewer.raise_(q)
                raised_at[q] = t0
            touched[q] = t0

        shown_witnesses: list[Character] = []
        for e in shot.shows:
            for q in e.raises:
                raise_(q)
            for q, lik in e.evidence.items():
                viewer.observe(q, lik, e.id)
                touched[q] = t0
            for c, m in e.acts.items():
                liking[c] += p.liking_rate * (m - liking[c])
            for c, d in e.fortune.items():
                realized[c] += d
            shown_witnesses += [c for c in e.witnesses if c not in shown_witnesses]
            now = e
        for q in shot.raises:
            raise_(q)
        for q, lik in shot.evidence.items():
            viewer.observe(q, lik, f"shot{i}")
            touched[q] = t0
        for q in shot.mentions:
            touched[q] = t0
        if shot.present is not None:
            present = shot.present
        elif shot.shows:
            present = tuple(shown_witnesses)

        # Evidence on a question the viewer hasn't asked accumulates silently and pays off
        # when something raises it (the flashback that recolours a scene).
        after = {q: viewer.belief(q) for q in story.questions}
        aware = [q for q in story.questions if q in viewer.aware]
        open_ = [q for q in aware if not viewer.resolved(q)]

        surprise_efk = sum(sqdist(after[q], before[q]) for q in aware)
        surprise = sum(concern(q) * sqdist(after[q], before[q]) for q in aware)
        bayes = sum(kl(after[q], before[q]) for q in aware)

        suspense_efk = suspense = 0.0
        curiosity = dread = hope = 0.0
        pending = []
        for q in open_:
            if q.kind == "outcome":
                due = raised_at[q] + q.deadline_in if q.deadline_in is not None else runtime
                v = resolve_prob(t0, t1, due, p.hazard_floor) * gini(after[q])
                suspense_efk += v
                suspense += concern(q) * v
                pending.append((due, concern(q) * gini(after[q])))
            else:
                sal = mean_salience(t0, t1, touched.get(q, t0), p.salience_half_life)
                curiosity += q.stakes * sal * entropy(after[q])
            for c in story.characters:
                if liking[c] <= 0:
                    continue
                for o, po in after[q].items():
                    f = q.fortune.get(o, {}).get(c, 0.0)
                    dread += q.stakes * liking[c] * po * max(0.0, -f)
                    hope += q.stakes * liking[c] * po * max(0.0, f)

        liked = {c: liking[c] for c in story.characters if liking[c] > 0}
        expected = {
            c: realized[c] + sum(after[q][o] * q.fortune.get(o, {}).get(c, 0.0)
                                 for q in viewer.aware for o in q.outcomes)
            for c in liked
        }
        fortune = sum(liked[c] * expected[c] for c in liked) / sum(liked.values()) if liked else 0.0

        # Irony: the viewer has seen evidence a character on screen hasn't (the distance from
        # the character's belief to what they'd believe knowing what the viewer knows).
        # Secret: the reverse. Only questions the viewer has raised are felt.
        irony = secret = 0.0
        minds = snaps[now]
        for c in present:
            for q in aware:
                w = (1.0 if q.spread(c) > 0 else p.irony_unconcerned) * q.stakes
                pool = viewer.pooled(minds[c], q)
                irony += w * tv(minds[c].belief(q), pool)
                secret += w * tv(after[q], pool)

        out.rows.append(Row(
            i, t0, t1, shot.text,
            {
                "suspense": suspense, "suspense_rate": suspense / shot.dur if shot.dur else 0.0,
                "suspense_efk": suspense_efk, "surprise": surprise, "surprise_efk": surprise_efk,
                "bayes_surprise": bayes, "curiosity": curiosity, "dread": dread, "hope": hope,
                "fortune": fortune, "irony": irony, "secret": secret,
            },
            {q.id: after[q] for q in story.questions if q in viewer.aware},
            {c.name: liking[c] for c in story.characters},
            pending,
            {q.id: after[q] for q in story.questions},
            tuple(c.name for c in present),
        ))
        t = t1
    return out

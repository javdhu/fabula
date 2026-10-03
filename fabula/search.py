"""The syuzhet optimizer. A Space lists what a cut may contain: event shots and viewer cues,
each with a duration range, optionally droppable or movable. A Goal scores a reading.
search() anneals over inclusion, order and durations and returns the best cut it found.

Items not marked movable keep the order they were added in; movable items may go anywhere
the constraints allow. An event shown before one that happened later in the fabula is
captioned as a flashback.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Callable

from .env import Env, fit
from .reader import Params, Reading, read
from .score import Cut, Event, Shot, Story


@dataclass(eq=False)
class Item:
    name: str
    event: Event | None
    shot: Shot | None  # prototype for a viewer cue
    dur: tuple[float, float]
    optional: bool
    movable: bool
    first: bool = False
    last: bool = False

    def __repr__(self) -> str:
        return self.name


class Space:
    def __init__(self, story: Story):
        self.story = story
        self.items: list[Item] = []
        self.order_pairs: list[tuple[Item, Item]] = []

    def event(self, e: Event, dur=(8.0, 20.0), *, optional=False, movable=False, first=False,
              last=False, name: str | None = None) -> Item:
        it = Item(name or e.id, e, None, tuple(dur), optional, movable, first, last)
        self.items.append(it)
        return it

    def events(self, *es: Event, dur=(8.0, 20.0)) -> list[Item]:
        return [self.event(e, dur) for e in es]

    def cue(self, name: str, move: Callable[[Cut], Cut], dur=(4.0, 10.0), *, optional=True,
            movable=True) -> Item:
        """A viewer-only shot made by a Cut move, e.g. lambda c: c.mislead(q, "a")."""
        scratch = Cut(self.story, "scratch")
        move(scratch)
        if len(scratch.shots) != 1:
            raise ValueError("a cue is exactly one shot")
        it = Item(name, None, scratch.shots[0], tuple(dur), optional, movable)
        self.items.append(it)
        return it

    def before(self, a: Item, b: Item) -> Space:
        """If both are in the cut, a comes before b."""
        self.order_pairs.append((a, b))
        return self

    def valid(self, order: list[Item]) -> bool:
        pos = {it: i for i, it in enumerate(order)}
        if any(it.first and pos[it] != 0 for it in order):
            return False
        if any(it.last and pos[it] != len(order) - 1 for it in order):
            return False
        fixed = [it for it in order if not it.movable]
        if [self.items.index(it) for it in fixed] != sorted(self.items.index(it) for it in fixed):
            return False
        return all(pos[a] < pos[b] for a, b in self.order_pairs if a in pos and b in pos)

    def build(self, name: str, order: list[Item], durs: dict[Item, float]) -> Cut:
        cut = Cut(self.story, name)
        latest = -math.inf
        for it in order:
            d = durs[it]
            if it.event is not None:
                e = it.event
                prefix = "Flashback: " if e.t < latest else ""
                latest = max(latest, e.t)
                cut.shot(d, prefix + e.text, shows=e)
            else:
                s = it.shot
                cut.shots.append(Shot(d, s.text, s.shows, s.raises, s.evidence, s.mentions, s.present))
        return cut


@dataclass
class Goal:
    fits: list[tuple[str, Env, float]] = field(default_factory=list)
    scalars: list[tuple[str, float, float]] = field(default_factory=list)  # key, weight, scale
    runtime: tuple[float, float] | None = None

    def fit(self, signal: str, env: Env, weight: float = 1.0) -> Goal:
        self.fits.append((signal, env, weight))
        return self

    def more(self, key: str, weight: float = 1.0, scale: float = 1.0) -> Goal:
        """Reward a summary value (see Reading.summary), saturating around `scale`."""
        self.scalars.append((key, weight, scale))
        return self

    def less(self, key: str, weight: float = 1.0, scale: float = 1.0) -> Goal:
        self.scalars.append((key, -weight, scale))
        return self

    def within(self, lo: float, hi: float) -> Goal:
        self.runtime = (lo, hi)
        return self

    def score(self, r: Reading) -> tuple[float, dict[str, float]]:
        parts: dict[str, float] = {}
        for sig, env, w in self.fits:
            parts[f"fit {sig}"] = w * fit(env, r.sample(sig, 120))["r"]
        summary = r.summary()
        for key, w, scale in self.scalars:
            parts[key] = w * math.tanh(summary[key] / scale)
        if self.runtime:
            lo, hi = self.runtime
            rt = r.cut.runtime
            parts["runtime"] = -max(0.0, lo - rt, rt - hi) / 10.0
        return sum(parts.values()), parts


@dataclass
class Result:
    cut: Cut
    score: float
    parts: dict[str, float]
    history: list[float]


def search(space: Space, goal: Goal, *, name: str = "searched", iters: int = 3000, seed: int = 0,
           t_start: float = 0.3, t_end: float = 0.002, params: Params | None = None,
           commit: bool = True) -> Result:
    rng = random.Random(seed)
    items = space.items
    order = [it for it in items]
    for _ in range(5000):
        if space.valid(order):
            break
        # Repair: keep fixed items in place, scatter movable ones, sometimes drop optional ones.
        order = [it for it in items if not it.movable]
        for it in (it for it in items if it.movable):
            if not (it.optional and rng.random() < 0.5):
                order.insert(rng.randrange(len(order) + 1), it)
    else:
        raise ValueError("no order satisfies the space's constraints")
    durs = {it: sum(it.dur) / 2 for it in items}

    def evaluate(o, d):
        r = read(space.build(name, o, d), params)
        return goal.score(r)

    cur_s, cur_p = evaluate(order, durs)
    best = (cur_s, cur_p, list(order), dict(durs))
    history = []
    for k in range(iters):
        temp = t_start * (t_end / t_start) ** (k / max(1, iters - 1))
        o, d = list(order), dict(durs)
        move = rng.random()
        if move < 0.25:
            it = rng.choice(items)
            if it.optional:
                if it in o:
                    o.remove(it)
                else:
                    o.insert(rng.randrange(len(o) + 1), it)
        elif move < 0.55:
            movers = [it for it in o if it.movable]
            if movers:
                it = rng.choice(movers)
                o.remove(it)
                o.insert(rng.randrange(len(o) + 1), it)
        else:
            it = rng.choice(o)
            lo, hi = it.dur
            d[it] = min(hi, max(lo, d[it] + rng.gauss(0, (hi - lo) / 4)))
        if not space.valid(o):
            continue
        s, p = evaluate(o, d)
        if s >= cur_s or rng.random() < math.exp((s - cur_s) / temp):
            order, durs, cur_s, cur_p = o, d, s, p
            if s > best[0]:
                best = (s, p, list(o), dict(d))
        history.append(cur_s)
    s, p, o, d = best
    cut = space.build(name, o, d)
    for sig, env, _ in goal.fits:
        cut.target(sig, env)
    if commit:
        space.story.cuts.append(cut)
    return Result(cut, s, p, history)

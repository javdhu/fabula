"""Patterns write a run of events into the fabula once; cuts shoot them with Cut.show,
as many times and in whatever order each cut wants. Each pattern records what it is
meant to do to the viewer; the reader says whether it did."""
from __future__ import annotations

from .score import Character, Cut, Event, Question, Story

# result -> (evidence on the goal, realized fortune for the hero). Craft knowledge (grade C):
# "yes, but" and "no, and" from the try-fail cycle.
TRY_FAIL = {
    "no-and": ({"no": 3.0}, -0.3),
    "no-but": ({"no": 1.5}, 0.1),
    "yes-but": ({"yes": 2.0}, -0.2),
    "yes": (None, 0.3),
    "no": (None, -0.5),
}


def try_fail(story: Story, hero: Character, goal: Question, results: list[str], *, t: float,
             spacing: float = 20.0, texts: list[str] | None = None) -> list[Event]:
    """Attempts at a binary goal ("yes"/"no"), starting at fabula time t. Each raises the goal."""
    events = []
    for k, result in enumerate(results):
        evidence, delta = TRY_FAIL[result]
        events.append(story.event(
            f"{goal.id}_try{k + 1}", texts[k] if texts else f"{hero.name} tries ({k + 1}): {result}",
            t=t + k * spacing, witnesses=[hero], raises=[goal],
            evidence={goal: evidence} if evidence else None,
            reveals={goal: result} if evidence is None else None, fortune={hero: delta}))
    return events


def ticking_clock(story: Story, id: str, text: str, victims: list[Character], *, t: float,
                  deadline: float, prior: float = 0.8, naive: float = 0.01, stakes: float = 1.0,
                  truth: str | None = None, witnesses=()) -> tuple[Question, Event]:
    """A threat with a deadline that the victims don't witness. Show the event to the viewer
    for irony and suspense; leave it out for a surprise."""
    q = story.question(id, f"Will it happen to {', '.join(v.name for v in victims)}?", prior=prior,
                       naive=naive, truth=truth, stakes=stakes, deadline_in=deadline,
                       fortune={"yes": {v: -1.0 for v in victims}})
    return q, story.event(f"{id}_threat", text, t=t, witnesses=witnesses, raises=[q])


def kishotenketsu(cut: Cut, link: Question, texts: tuple[str, str, str, str], *,
                  durs: tuple[float, float, float, float] = (30, 30, 20, 20)) -> None:
    """Ki introduces, sho develops, ten brings in something unrelated (raising the mystery
    of how it connects), ketsu shows the connection. No conflict needed."""
    if link.kind != "mystery":
        raise ValueError("the link question should be a mystery")
    cut.hold(durs[0], texts[0])
    cut.hold(durs[1], texts[1])
    cut.shot(durs[2], texts[2], raises=(link,))
    cut.reveal(link, durs[3], texts[3])

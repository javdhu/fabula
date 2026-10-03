from pathlib import Path

from fabula import read
from fabula.load import stories
from fabula.search import Goal, Space, search

SCORES = Path(__file__).parent.parent / "scores"


def butler_space():
    s = stories(SCORES / "butler.py")[0]
    s.cuts.clear()
    space = Space(s)
    poison = space.event(s.get("poison"), (10, 20), optional=True, movable=True)
    drink = space.event(s.get("drink"), (10, 20))
    death = space.event(s.get("death"), (10, 20), last=True)
    return s, space, poison, drink, death


def test_search_finds_suspense_order():
    s, space, poison, drink, death = butler_space()
    r = search(space, Goal().more("suspense_total", 1, 0.2), iters=400, seed=3)
    texts = [x.text for x in r.cut.shots]
    assert texts[0] == s.get("poison").text, texts


def test_search_finds_curiosity_order():
    s, space, poison, drink, death = butler_space()
    death.last = False
    death.movable = True
    r = search(space, Goal().more("curiosity_mean", 1, 0.3).less("suspense_total", 1, 0.1),
               iters=600, seed=4)
    texts = [x.text for x in r.cut.shots]
    assert texts[0] == s.get("death").text, texts
    assert any(t.startswith("Flashback: ") for t in texts)


def test_search_respects_constraints():
    s, space, poison, drink, death = butler_space()
    space.before(drink, poison)
    r = search(space, Goal().more("suspense_total"), iters=300, seed=5)
    texts = [x.text for x in r.cut.shots]
    if any(s.get("poison").text in t for t in texts):
        assert texts.index(next(t for t in texts if s.get("poison").text in t)) > texts.index(s.get("drink").text)
    assert texts[-1].endswith(s.get("death").text)

from pathlib import Path

from fabula import Story, read
from fabula.env import REAGAN, Env, fit
from fabula.patterns import try_fail
from fabula.scope import build

SCORES = Path(__file__).parent.parent / "scores"


def test_env_shapes():
    e = Env([0, 1, 0], [1, 3])
    assert e.at(0) == 0 and abs(e.at(0.25) - 1) < 1e-9 and e.at(1) == 0
    late = Env([0, 1], curve=4)
    assert late.at(0.5) < 0.5  # positive curve bends late
    hole = REAGAN["man_in_hole"].sample(50)
    assert hole.index(min(hole)) not in (0, 49)
    assert fit(REAGAN["icarus"], REAGAN["icarus"].sample(80))["r"] > 0.999


def test_mislead_buys_surprise():
    def story(mislead):
        s = Story("x")
        q = s.question("who", "Who?", ("a", "b", "c"), kind="mystery", truth="c")
        cut = s.cut("c")
        cut.shot(10, raises=[q])
        if mislead:
            cut.mislead(q, "a", 5)
        else:
            cut.hold(6)
        cut.reveal(q)
        return read(cut).series("surprise")[-1]
    assert story(True) > 1.5 * story(False)


def test_try_fail_moves_belief_and_fortune():
    s = Story("x")
    hero = s.character("Hero", liking=0.5)
    goal = s.question("goal", "Win?", truth="yes", fortune={"yes": {hero: 1}, "no": {hero: -1}})
    cut = s.cut("c")
    cut.show(*try_fail(s, hero, goal, ["no-and", "yes-but", "yes"], t=0), dur=20)
    r = read(cut)
    p = [row.beliefs["goal"]["yes"] for row in r.rows]
    assert p[0] < 0.5 and p[0] < p[1] < 1 and p[2] == 1.0
    f = r.series("fortune")
    assert f[0] < 0 and f[2] > f[1]


def test_scope_builds_every_score():
    for path in SCORES.glob("*.py"):
        data = build(path)
        assert data["cuts"] and all(c["shots"] for c in data["cuts"])

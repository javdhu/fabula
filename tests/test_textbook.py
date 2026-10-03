"""M0 checks: the math does what the theories say it does. These are not evidence that
the theories are right about real viewers; that is M5's job."""
from pathlib import Path

from fabula import read
from fabula.load import load

SCORES = Path(__file__).parent.parent / "scores"


def readings(name):
    return {c.name: read(c) for c in load(SCORES / name)}


def test_hitchcock_bomb():
    r = readings("bomb.py")
    informed, blind = r["informed"].summary(), r["blind"].summary()
    assert informed["suspense_total"] > 10 * max(blind["suspense_total"], 1e-6)
    # The informed viewer takes a jolt when the bomb is planted, not when it goes off.
    assert r["blind"].series("surprise")[-1] > 10 * r["informed"].series("surprise")[-1]
    assert informed["irony_mean"] > 0 and blind["irony_mean"] == 0
    # Suspense climbs as the timer runs down.
    rates = r["informed"].series("suspense_rate")[2:6]
    assert rates == sorted(rates)


def test_brewer_lichtenstein_orders():
    r = readings("butler.py")
    s = {k: v.summary() for k, v in r.items()}
    assert max(s, key=lambda k: s[k]["suspense_total"]) == "suspense"
    assert max(s, key=lambda k: s[k]["curiosity_mean"]) == "curiosity"
    assert max(s, key=lambda k: s[k]["surprise_total"]) == "surprise"
    # The suspense cut lets the viewer know what the lord doesn't; the others make the
    # viewer chase what the butler knows.
    assert s["suspense"]["irony_mean"] > s["surprise"]["irony_mean"]
    assert s["suspense"]["secret_mean"] == 0
    assert s["curiosity"]["secret_mean"] > 0 and s["surprise"]["secret_mean"] > 0

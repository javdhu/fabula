"""Ely, Frankel & Kamenica (2015): when information arrives the way the viewer expects,
expected total surprise equals total suspense. Monte Carlo over stories whose answer
arrives by the viewer's own hazard model."""
import random

from fabula import Params, Story, read
from fabula.reader import resolve_prob


def sample(rng, prior=0.3, deadline=60.0, step=3.0, params=Params()):
    truth = "yes" if rng.random() < prior else "no"
    s = Story("efk")
    q = s.question("q", "?", prior=prior, truth=truth, deadline_in=deadline)
    cut = s.cut("c")
    cut.shot(step, raises=[q])
    t = step
    while True:
        p = resolve_prob(t - step, t, deadline, params.hazard_floor)
        if rng.random() < p:
            cut.shot(step, reveals={q: truth})
            return read(cut, params)
        cut.shot(step)
        t += step


def test_expected_surprise_equals_suspense():
    rng = random.Random(7)
    sus = sur = 0.0
    n = 6000
    for _ in range(n):
        r = sample(rng)
        sus += sum(r.series("suspense_efk"))
        # The first shot's surprise is the jump from naive to prior when the question is raised.
        sur += sum(r.series("surprise_efk")[1:])
    assert abs(sur - sus) / sus < 0.04, (sur / n, sus / n)

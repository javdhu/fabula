"""A panel that believes exactly what the design says should measure the design's curves."""
import math
from pathlib import Path

from fabula import read
from fabula.load import load
from fabula.measure import analyse

SCORES = Path(__file__).parent.parent / "scores"


def test_ideal_panel_agrees_with_design():
    cut = next(c for c in load(SCORES / "vault.py") if c.name == "twist")
    r = read(cut)
    qs = cut.story.questions

    def answer(latent, aware):
        return {"beliefs": {q.id: dict(latent[q.id]) for q in qs},
                "asks": [q.id for q in qs if q.id in aware],
                "soon": {q.id: 0.3 for q in qs}, "said": []}
    base = answer({q.id: q.naive for q in qs}, set())
    answers = [[base, base]] + [[answer(row.latent, row.beliefs)] * 2 for row in r.rows]
    m = analyse(cut, answers)
    assert m.agreement["surprise"] > 0.95
    assert m.agreement["dread"] > 0.9
    assert all(v is None or v > 0.99 for k, v in m.agreement.items() if k.startswith("P("))
    assert not any(f.startswith(("leak", "early")) for f in m.flags)

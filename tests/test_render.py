"""Contracts are pure; the claude -p calls are exercised by `fabula render`, not here."""
from pathlib import Path

from fabula import read
from fabula.load import load
from fabula.render import check, contracts

SCORES = Path(__file__).parent.parent / "scores"


def cut(name):
    return next(c for c in load(SCORES / "vault.py") if c.name == name)


def test_twist_contract_hides_betrayal_until_last_shot():
    cons = contracts(read(cut("twist")))
    assert all(any("sell Mara out" in k for k in c["keep_hidden"]) for c in cons[:-1])
    assert not any("sell Mara out" in k for k in cons[-1]["keep_hidden"])
    assert any("sell Mara out" in m for m in cons[-1]["belief_moves"])


def test_check_flags_leaks_and_unclear_reveals():
    r = read(cut("twist"))
    honest = [{q: dict(b) for q, b in row.latent.items()} for row in r.rows]
    assert check(r, honest) == []
    # A genre prior the probe brings in before any shot is not a leak.
    base = {q.id: dict(q.naive) for q in r.cut.story.questions}
    base["vault"] = {"yes": 0.8, "no": 0.2}
    primed = [{q: dict(b) for q, b in row.latent.items()} for row in r.rows]
    for p in primed:
        if p["vault"]["yes"] < 1:
            p["vault"] = {"yes": min(0.99, p["vault"]["yes"] + 0.3), "no": 0}
            p["vault"]["no"] = 1 - p["vault"]["yes"]
    assert [f for f in check(r, primed, base) if f.question == "vault"] == []
    leaky = [{q: dict(b) for q, b in row.latent.items()} for row in r.rows]
    leaky[3]["betray"] = {"yes": 0.9, "no": 0.1}
    leaky[-1]["betray"] = {"yes": 0.4, "no": 0.6}
    kinds = {(f.shot, f.kind) for f in check(r, leaky)}
    assert (3, "leak") in kinds and (len(r.rows) - 1, "unclear") in kinds

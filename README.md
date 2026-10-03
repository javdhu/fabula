# Fabula

A story synthesizer in the spirit of SuperCollider. A score describes a fabula (what happens,
who sees it) and one or more cuts (what the camera shows, in what order, for how long). A
viewer model reads each cut and emits signals over screen time: suspense, surprise,
curiosity, dramatic irony, secrets, dread, hope and liked characters' fortune.

    uv run fabula curves scores/bomb.py --png runs/bomb.png
    uv run pytest -q

- `fabula/score.py`: Story, Character, Question, Event, Cut, Shot.
- `fabula/reader.py`: the viewer model. Formulas and sources in `docs/SIGNALS.md`.
- `scores/`: score files. Every top-level Story's cuts are read.
- `docs/PLAN.md`: milestones and open risks.

Scores are Python. Questions carry the viewer's prior, the naive belief of someone who hasn't
thought to ask, the truth, stakes, a deadline, and each outcome's fortune per character.
Events and shots carry evidence as likelihoods (`evidence={q: {"yes": 3}}`) or `reveals`.

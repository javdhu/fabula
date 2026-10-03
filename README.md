# Fabula

A story synthesizer in the spirit of SuperCollider. A score describes a fabula (what happens,
who sees it) and one or more cuts (what the camera shows, in what order, for how long). A
viewer model reads each cut and emits signals over screen time: suspense, surprise,
curiosity, dramatic irony, secrets, dread, hope and liked characters' fortune.

    uv run fabula curves scores/bomb.py --png runs/bomb.png
    uv run fabula scope scores/vault.py      # live page on 127.0.0.1:8796, redraws on save
    uv run fabula render scores/vault.py --cut twist   # shot list + viewer probe, runs/vault/twist/
    uv run fabula measure scores/vault.py --cut twist  # viewer panel over that render; the scope shows it dotted
    uv run pytest -q

On a server the scope runs as the user unit `fabula-scope` (started with systemd-run; not
enabled at boot). From another machine: `ssh -N -L 18796:localhost:8796 <server>`, then localhost:18796.

- `fabula/score.py`: Story, Character, Question, Event, Cut, Shot.
- `fabula/reader.py`: the viewer model. Formulas and sources in `docs/SIGNALS.md`.
- `fabula/patterns.py`: patterns that write runs of events into the fabula (try-fail,
  ticking clock) or shots into a cut (kishōtenketsu). Cuts shoot events with `cut.show`.
- Moves on a cut: `hold`, `hint` (a plant, if the question isn't raised yet), `mislead`,
  `reveal`, `show`.
- `fabula/env.py`: target envelopes (Reagan's six arcs, Freytag, or your own `Env`) and
  shape fits; attach with `cut.target("fortune", REAGAN["icarus"])`.
- `fabula/scope.py` + `scope.html`: the live scope. It reloads scores and the engine on save;
  restart the unit after editing `scope.py` itself.
- `fabula/search.py`: the syuzhet optimizer. A `Space` lists event shots and viewer cues with
  duration ranges, optional/movable flags and `before` constraints; a `Goal` combines shape
  fits (`fit`), summary values (`more`, `less`) and a runtime window (`within`); `search`
  anneals over inclusion, order and durations. `scores/vault_search.py` searches the vault
  toward thriller, mystery, twist and an Oedipus fortune arc.
- `fabula/render.py`: turns a cut into a shot list. Each shot gets a disclosure contract
  from the reading (what the viewer sees, which beliefs move how far, what stays hidden);
  Opus writes the shots; a Sonnet probe per shot prefix, seeing only what is on screen,
  reports the viewer's beliefs; shots where the probe runs ahead of the design (leaks) or a
  reveal doesn't land are rewritten and re-probed. Calls are `claude -p` on the
  subscription with a minimal context (no tools, no CLAUDE.md, no MCP; about 1k tokens).
- `fabula/measure.py`: a panel of viewers with different temperaments reads a rendered cut
  prefix by prefix. Unprimed, each says what they are asking themselves (mapped onto the
  score's questions, or flagged as new); then each answers the score's questions. Panel
  means go through the design's formulas, giving measured suspense, surprise, curiosity and
  dread, compared shot by shot (Pearson r), plus questions raised early or not tracked.
- `scores/`: score files. Every top-level Story's cuts are read.
- `docs/PLAN.md`: milestones and open risks.

Scores are Python. Questions carry the viewer's prior, the naive belief of someone who hasn't
thought to ask, the truth, stakes, a deadline, and each outcome's fortune per character.
Events and shots carry evidence as likelihoods (`evidence={q: {"yes": 3}}`) or `reveals`.

# Plan

Target: film and video beats first (2026-10-03). Python, `claude -p` for writing
and viewer panels.

| Milestone | Done when |
|---|---|
| M0 Viewer core | Score model, beliefs, EFK suspense/surprise, curiosity, irony/secret, disposition. Hitchcock's bomb and Brewer & Lichtenstein's three orders give the textbook curves; EFK identity holds. **Done.** |
| M1 Instrument | Moves (hold, hint/plant, mislead, reveal, show), patterns (try-fail, ticking clock, kishōtenketsu), envelopes (Reagan's six, Freytag, custom Env) with shape fits, live scope on a server. `scores/vault.py` cuts one heist as twist and as irony. **Done.** Not yet: scene/sequel, drawn envelopes. |
| M2 Syuzhet optimizer | Search shot order, disclosures, foreshadowing inserts and shot lengths to fit a target envelope; one fabula cut as thriller, mystery and twist. |
| M3 Render | Cut → shot list (framing, what the camera reveals, sound, on-screen text) via `claude -p`, with per-shot leak checks. |
| M4 Measure | Viewer panel: fresh Claude instances read the shot list shot by shot and give probabilities on the open questions; measured EFK curves vs designed; repair loop. Keyframe images later. |
| M5 Calibrate | Against human data: TRIPOD turning points (Papalampidi et al. 2019), LIRIS-ACCEDE continuous valence/arousal (Baveye et al. 2015), Wilmot & Keller 2020 suspense ratings, shot-length statistics (Cutting et al. 2010). Report which signals predict what; tune weights. |
| M6 Taste | Learn from the user's picks (soul engine pattern). |
| Later | Story sifting over simulation logs; drama manager for games. |

Risks: a Claude viewer panel is not an audience (M5 before any curve is called true);
fitting curves breeds formula (curves are an instrument; add constraint cards and a
freshness ledger); measured suspense only covers the questions asked (automatic question
extraction in M4); renders leak twists (per-shot probes); panel runs cost subscription
usage.

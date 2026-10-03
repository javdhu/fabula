# Plan

Target: film and video beats first (2026-10-03). Python, `claude -p` for writing
and viewer panels.

| Milestone | Done when |
|---|---|
| M0 Viewer core | Score model, beliefs, EFK suspense/surprise, curiosity, irony/secret, disposition. Hitchcock's bomb and Brewer & Lichtenstein's three orders give the textbook curves; EFK identity holds. **Done.** |
| M1 Instrument | Moves (hold, hint/plant, mislead, reveal, show), patterns (try-fail, ticking clock, kishōtenketsu), envelopes (Reagan's six, Freytag, custom Env) with shape fits, live scope on a server. `scores/vault.py` cuts one heist as twist and as irony. **Done.** Not yet: scene/sequel, drawn envelopes. |
| M2 Syuzhet optimizer | Simulated annealing over inclusion, order (flashbacks captioned) and shot lengths against a Goal. The vault searched as thriller (opens on Teo's text: suspense 1.58, irony 1.56), mystery (withholds, asks, clue, flashback: curiosity 0.215) and twist (withholds, misleads: surprise 1.71, irony 0.07). **Done.** Gaps: no reward for a fair twist (planted clues that make the reveal feel earned), so foreshadowing is only chosen for irony or curiosity. |
| M3 Render | Cut → disclosure contracts → Opus shot list → Sonnet probe per shot prefix plus a no-shot baseline → per-shot blame for leaks and unclear reveals → targeted rewrites. The vault twist cut: 10 shots, two repairs (escape and tip-off reveals didn't land), then no flags. **Done.** Findings: the probe brings genre priors (it expects Mara to open the vault, 60-85%, while she fails; the design says 18-50%), and naming a question primes it (betrayal 20-35% before any clue). Per-shot blame ignores both, but the priors are real information for M5. Writers can add beats outside the contract (the repaired last shot reopens 'caught' as a cliffhanger); add a contract-drift check that probes for unlisted questions. |
| M4 Measure | Viewer panel: fresh Claude instances read the shot list shot by shot and give probabilities on the open questions; measured EFK curves vs designed; repair loop. Keyframe images later. |
| M5 Calibrate | Against human data: TRIPOD turning points (Papalampidi et al. 2019), LIRIS-ACCEDE continuous valence/arousal (Baveye et al. 2015), Wilmot & Keller 2020 suspense ratings, shot-length statistics (Cutting et al. 2010). Report which signals predict what; tune weights. |
| M6 Taste | Learn from the user's picks (soul engine pattern). |
| Later | Story sifting over simulation logs; drama manager for games. |

Risks: a Claude viewer panel is not an audience (M5 before any curve is called true);
fitting curves breeds formula (curves are an instrument; add constraint cards and a
freshness ledger); measured suspense only covers the questions asked (automatic question
extraction in M4); renders leak twists (per-shot probes); panel runs cost subscription
usage.

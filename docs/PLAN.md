# Plan

Target: film and video beats first (2026-10-03). Python, `claude -p` for writing
and viewer panels.

| Milestone | Done when |
|---|---|
| M0 Viewer core | Score model, beliefs, EFK suspense/surprise, curiosity, irony/secret, disposition. Hitchcock's bomb and Brewer & Lichtenstein's three orders give the textbook curves; EFK identity holds. **Done.** |
| M1 Instrument | Moves (hold, hint/plant, mislead, reveal, show), patterns (try-fail, ticking clock, kishōtenketsu), envelopes (Reagan's six, Freytag, custom Env) with shape fits, live scope on a server. `scores/vault.py` cuts one heist as twist and as irony. **Done.** Not yet: scene/sequel, drawn envelopes. |
| M2 Syuzhet optimizer | Simulated annealing over inclusion, order (flashbacks captioned) and shot lengths against a Goal. The vault searched as thriller (opens on Teo's text: suspense 1.58, irony 1.56), mystery (withholds, asks, clue, flashback: curiosity 0.215) and twist (withholds, misleads: surprise 1.71, irony 0.07). **Done.** Gaps: no reward for a fair twist (planted clues that make the reveal feel earned), so foreshadowing is only chosen for irony or curiosity. |
| M3 Render | Cut → disclosure contracts → Opus shot list → Sonnet probe per shot prefix plus a no-shot baseline → per-shot blame for leaks and unclear reveals → targeted rewrites. The vault twist cut: 10 shots, two repairs (escape and tip-off reveals didn't land), then no flags. **Done.** Findings: the probe brings genre priors (it expects Mara to open the vault, 60-85%, while she fails; the design says 18-50%), and naming a question primes it (betrayal 20-35% before any clue). Per-shot blame ignores both, but the priors are real information for M5. Writers can add beats outside the contract (the repaired last shot reopens 'caught' as a cliffhanger); add a contract-drift check that probes for unlisted questions. |
| M4 Measure | Panel of 4 Sonnet viewers with temperaments, two calls per prefix (unprimed questions, then the battery), Opus maps their questions onto the score. Vault twist render, design vs panel r: suspense 0.91, surprise 0.91, P(truth) 0.88-0.98, curiosity 0.42, dread 0.26. Findings: viewers raise "who brought the guard back?" as soon as they see him turn round (shot 3, not the design's shot 9), suspect Teo from the first shot (heist convention), and ask "is the guard in on it?", which the score lacks; that is why curiosity and dread disagree. Asking viewers whether a question is on their mind primes it (r for curiosity was 0.18 that way), hence the unprimed pass. **Done.** Not yet: repair loop driven by the panel, keyframe images, irony measurement. |
| M5 Calibrate | Started. Data: Bente et al. 2022 Love Field continuous suspense (3 conditions, ~34 viewers each) and TRIPOD on a server. Love Field: suspense signals r 0.80-0.84 with humans but a step at the reveal gets 0.89 and a ramp 0.82; within the build-up the model only just beats a ramp. Hypotheses (music, framing cues, dread over uncertainty, relief undershoot) in docs/CALIBRATION.md; not fitted on one film. TRIPOD (20 films, Sonnet reader, 19 recognised): "shift" ratings separate turning points weakly (AUC 0.625; hit rate 0.20 vs 0.118 random), surprise less; points at a missing goal-change signal. Next: more continuous-suspense data (Wilmot & Keller on request). |
| M6 Taste | Learn from the user's picks (soul engine pattern). |
| Later | Story sifting over simulation logs; drama manager for games. |

Risks: a Claude viewer panel is not an audience (M5 before any curve is called true);
fitting curves breeds formula (curves are an instrument; add constraint cards and a
freshness ledger); measured suspense only covers the questions asked (automatic question
extraction in M4); renders leak twists (per-shot probes); panel runs cost subscription
usage.

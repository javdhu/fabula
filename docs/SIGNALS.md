# Signals

Every signal is computed per shot from the viewer's beliefs. A question's belief is its base
(`naive` until raised, `prior` after) times every likelihood the viewer has seen, normalized.
Evidence on a question the viewer hasn't raised accumulates silently and counts once it is
raised; that is how a flashback recolours an earlier scene.

Evidence grades: A = measured on human audiences for this quantity; B = formal theory with
partial or indirect support; C = craft knowledge. Weights are untuned until M5.

| Signal | Definition | Source | Grade |
|---|---|---|---|
| surprise_efk | Σ_q ‖μ_after − μ_before‖² over raised questions | Ely, Frankel & Kamenica 2015, JPE 123(1) | B |
| surprise | same, each question weighted by concern | EFK + Zillmann | B |
| bayes_surprise | Σ_q KL(μ_after ‖ μ_before) | Itti & Baldi 2009, Vision Research 49(10) | A (attention, not story) |
| suspense_efk | Σ_q P(answer arrives in shot) × (1 − Σ_o μ_o²) for open outcome questions | EFK, continuous-time hazard version | B |
| suspense | same, weighted by concern | EFK + Zillmann 1996; Comisky & Bryant 1982 | B |
| curiosity | Σ_q stakes × salience × H(μ)/log K for open mystery questions; salience halves every 90 s untouched | Loewenstein 1994, Psych Bulletin 116(1) | B |
| irony | Σ over characters on screen and raised questions: TV distance from the character's belief to the pooled belief (everything the viewer or the character has seen) | Gerrig 1993; Hitchcock/Truffaut 1966 | C→B |
| secret | the reverse: TV distance from the viewer's belief to the pooled belief | as above | C→B |
| dread / hope | Σ_q stakes × liking⁺ × E_μ[harm] / E_μ[gain] for liked characters | Zillmann's affective disposition theory | B |
| fortune | liking-weighted expected fortune of liked characters (realized + open questions) | Reagan et al. 2016, EPJ Data Science 5:31 (arc shapes) | A (text arcs) |

Observations are kept by source (event id, or the shot for viewer-only cues), so pooling a
viewer and a character never counts a shared event twice. Viewer-only cues include red
herrings: a character who voices one doesn't hold it as evidence, which overstates irony
slightly until characters can share cues.

Concern for a question: `stakes × (0.2 + Σ_c |liking_c| × fortune spread_c / 2)`.
Liking moves toward the morality of each witnessed act at rate 0.35.

## Suspense in screen time

The viewer expects the answer to an outcome question by its deadline (`deadline_in` seconds
after it is raised; without one, by the end of the film). The arrival hazard is
h(t) = 1 / max(due − t, 2 s). If the answer arrives it settles the question, so the
expected squared belief change over a shot is P(arrival) × gini(μ). This makes EFK
suspense exact under that expectation, and `tests/test_efk.py` checks EFK's identity:
when answers arrive the way the viewer expects, expected total surprise equals total
suspense (Monte Carlo, within 4%).

A consequence worth knowing: under EFK total suspense on a question is bounded by its
uncertainty when raised. A deadline moves suspense around in time; it doesn't add any.
More suspense comes from new questions, higher concern, or reversals that reopen
uncertainty. Whether viewers' felt suspense tracks this rate, its integral, or something
like Comisky & Bryant's low-odds peak is the M5 calibration question.

## Not yet modelled

Story clock vs screen clock (deadlines are in screen seconds); character-specific priors;
event segmentation (Zacks et al. 2007) and shot-length rhythm (Cutting et al. 2010);
causal coherence (Trabasso & van den Broek 1985); empathy beyond liking.

## Known gap: earned reveals

Nothing yet rewards a reveal the viewer could have seen coming in hindsight (plants that
make a twist feel fair rather than arbitrary). A planted clue currently only lowers the
surprise it pays off. Candidate: at a reveal, the log-likelihood the viewer's silent
observations gave the truth, i.e. how much the clues pointed at it once you know to look.

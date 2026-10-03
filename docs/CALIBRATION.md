# Calibration

## Data on a server (gitignored, `data/`, not redistributed)

- `data/osf-suspense`: Bente, Kryston, Jahn & Schmälzle (2022), "Building blocks of
  suspense", Humanities & Social Sciences Communications, OSF ny9cw (public, no licence
  set). Continuous felt suspense (slider -4..+4, 25 Hz) and physiology (GSR, IBI, PVA) for
  the short film Love Field (Raitthe 2008), 33-35 viewers in each of three conditions:
  `A` audio-visual, `S` audio only, `V` video only. The film starts 2.05 min into each
  recording.
- `data/tripod`: Papalampidi, Keller & Lapata (2019) TRIPOD, 99 films with turning points
  on synopses and screenplay scenes (GitHub, no licence stated; research use).

## Love Field, 2026-10-03

`uv run python -m fabula.calibrate`; score `scores/love_field.py`, written from the paper's
plot summary and the event marks in its Fig. 2 (so after seeing the human curve).

Pearson r with mean human suspense, best lag 0-10 s:

| signal | AV | audio only | video only | AV, build-up only |
|---|---|---|---|---|
| suspense_rate | 0.80 | 0.73 | 0.90 | 0.78 |
| uncertainty (EFK without hazard) | 0.84 | 0.79 | 0.83 | 0.76 |
| dread | 0.69 | 0.62 | 0.90 | 0.73 |
| irony | 0.67 | 0.61 | 0.87 | 0.71 |
| fortune (liked) | -0.85 | -0.84 | -0.89 | -0.61 |
| surprise | 0.05 | 0.06 | 0.13 | 0.23 |
| null: step at the reveal | 0.89 | 0.90 | 0.63 | flat |
| null: ramp to the reveal | 0.82 | 0.76 | 0.89 | 0.75 |

Verdict: the model has the right shape and almost no advantage over a ramp on this film.
One film whose felt suspense is mostly "build, then relief" can't separate the signals.

What the curves show, as hypotheses for more data rather than fits:

1. Music carries tension with no story. In the opening field shot (12-94 s) AV viewers rise
   slowly while video-only viewers fall. The model has no music term.
2. Framing cues (phone, wallet) raise felt suspense before any harm is shown; the model
   treats them as mystery only and waits for the bloody handkerchief.
3. In the anticipatory phase viewers stay tense while nearly sure of a bad outcome. EFK
   uncertainty falls as certainty grows; dread holds. Supports Zillmann / Comisky & Bryant
   (likely harm to a liked character) over pure uncertainty for felt suspense.
4. Relief undershoots: after the reveal ratings fall well below the pre-film level over
   about 20 s. The model drops at once to its resting level. Candidate: excitation
   transfer (Zillmann), a decaying negative term after a good resolution.
5. Sliders trail the screen by 0-10 s and smooth it.

Next data needed: more films or stories with continuous human suspense (Wilmot & Keller
2020 sentence ratings on request from the authors; Lehne & Koelsch 2015), so a felt-suspense
composite (uncertainty, dread, music cue, relief) can be fitted on some works and tested on
others.

![Love Field calibration](love_field_calibration.png)

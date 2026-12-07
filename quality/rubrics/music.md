# Music

Question: does the music work *under* the picture and the feeling, or does it announce itself?

| Score | Meaning |
|---|---|
| 5 | Mood matches the feeling; ducks under speech, breathes on the beat; cuts land on the music; clean highs. |
| 4 | Right mood, clean mix; weak sync with the picture. |
| 3 | A library "it'll do"; not tied to the picture. |
| 2 | Wrong tone (corporate uplift, a rising finale nobody earned) or it fights the voice. |
| 1 | Grating (clipping, harsh highs) or no music at all: dead air. |

**Red lines (from real verdicts):** harsh/bright beds (measured 1.2–2.0 % energy in 5–12 kHz, cleaned 0.5–0.6 %);
corporate inspirational music; music synthesised in code; harsh effects over silence; copyrighted melodies.
**What has worked:** sparse solo piano as the default bed; a per-brand mood map; always audition 2–3 candidates.

| Measure | ok | warn | error |
|---|---|---|---|
| Music harshness (speech-free parts, 5–12 kHz share) | < 0.009 | 0.009–0.011 | ≥ 0.011 |
| Clipping (samples at full scale) | 0 | < 0.05 % | ≥ 0.05 % |
| True peak | ≤ −1 dBTP | > −1 | |
| Dead air (−45 dB, ≥ 1.2 s) | none | any | |

Fix: run the bed through `music/clean.txt`. The model cannot hear: numbers catch harshness, not mood. Ask the creator.

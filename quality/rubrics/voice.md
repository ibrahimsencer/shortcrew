# Voice

Question: does it sound like the character, or like a machine reading the text?

| Score | Meaning |
|---|---|
| 5 | Voice fits character and audience; feeling shifts line to line; pronunciation perfect; relaxed pace. |
| 4 | Natural, one stumble or one flat line. |
| 3 | Clear but obviously TTS; no feeling. |
| 2 | Wrong pronunciation (names, numbers), the voice drifts between lines, wrong age or gender. |
| 1 | Robotic (OS speech), clipped, invented mumbling. |

**Red lines (from real verdicts):** OS text-to-speech voices; clones that drift from the reference; broadband noise beds,
buzzes and beeps; paid voices without the creator's approval and a cost estimate.
**Pronunciation:** write the spoken form in the line's `say` field ("Istanbool", "Fooks") and keep `text` for captions.

| Measure | ok | warn | error |
|---|---|---|---|
| Script vs heard (Whisper) | ≥ 0.90 | 0.75–0.90 | < 0.75 |
| Pace (English) | 1.8–3.3 words/s | outside | |
| Loudness | −16.5 … −13 LUFS | | more than 4 LU off |

Read the diff for names and numbers: a spelling difference is fine, a changed word is not.

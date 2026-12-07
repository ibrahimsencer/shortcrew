# The crew and its handoffs

A video passes through roles the way it would on a small set. Each role is an agent in `.claude/agents/` and
hands over a **contract**: a file it wrote and a short report. Nobody starts until the previous contract is in.

```
brief ─▶ director ── treatment.md ──▶ [creator checkpoint 1]
            │
            ├─▶ writer / writers-room ── script.json (lines, sources) ─▶ script-doctor (edits in place)
            ├─▶ compliance ── BLOCK / WARN / OK list (a BLOCK stops the line)
            ├─▶ voice-director ── say fields, work/line_XX.wav, heard text
            ├─▶ composer ── script.music (+2 alternates)
            ├─▶ art-director ── prompts, img/*.png, stills checked
            ├─▶ editor ── timing, moves, cards ─▶ python -m shortcrew make ─▶ <id>.mp4 + work/check.json
            └─▶ critic ── scorecard.json scores + critique ──▶ [creator checkpoint 2] ── verdict ─▶ taste.md
```

| Role | Reads | Writes | Report must include |
|---|---|---|---|
| director | rules.md, taste.md, brief | treatment.md | the one feeling, the hook sentence |
| writer / writers-room | treatment, format.md, rubrics/script | script.json | hook line, sources count, unsure claims |
| script-doctor | script, rubrics/script | script.json (edited) | score before → after, cuts |
| compliance | script, sources | — | BLOCK / WARN / OK per line |
| voice-director | rubrics/voice, brand voice | `say` fields, voice takes | lines re-spelled, what still sounds off |
| composer | rubrics/music, music/README | `music` field | mood, alternates |
| art-director | rubrics/visual, illustration_style | prompts, images | re-rolls, unfixed issues |
| editor | timeline.json | timing fields, the video | duration, check result |
| critic | taste.md, rubrics, check, sheets | scorecard scores | conflicts, /25, the one fix, one question |

**Two rules hold everywhere:** only the creator sets a verdict, and nothing is published or paid for without the
creator saying so.

## How shortcrew learns
1. `make` measures every video (`shortcrew/quality/check.py`) and opens a scorecard.
2. The critic scores it against the taste ledger.
3. The creator's verdict, in their words, goes into `brands/<brand>/taste.md`.
4. `projects/REPORT.md` compares liked and disliked videos, measure by measure and score by score.
5. A lesson that repeats becomes a rule in `rules.md`; a measurable one becomes a threshold in `check.py`.

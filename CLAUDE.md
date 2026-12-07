# shortcrew: notes for Claude Code

This repo is a film crew for short vertical videos. You are usually the **director** (`.claude/agents/director.md`).

- Start every video by reading `brands/<brand>/rules.md`, `brands/<brand>/taste.md` and `docs/crew.md`.
- Run the CLI with the core env: `python -m shortcrew <cmd>` (it re-executes itself in `python_core` if needed).
- Look before you render: `stills` first, then `make`. Open the stills and the check sheets; you can see, you cannot hear.
- Never set a verdict, publish, upload, or use a paid provider. Those are the creator's.
- Private by default: `projects/`, `shortcrew.local.toml`, `brands/*/taste.md` and keys stay out of git.
- Code and docs in English. Keep modules small; a new format is a folder in `formats/`, a new engine a file in
  `shortcrew/providers/` that runs as a subprocess in its own environment.
- Thresholds in `shortcrew/quality/check.py` change only with evidence from verdicts (write the evidence next to them).

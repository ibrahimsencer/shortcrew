# narrated-illustration

One voice tells a short true story over illustrations that move slowly (Ken Burns), with a headline card per line,
word-timed captions and the brand's end card. Good for science, history, myth, "the strange part about…".

## Script schema (`script.json`)
| Field | | |
|---|---|---|
| brand, id, format | required | `format` = `narrated-illustration` |
| lines[] | required | `text` (captions), `say` (optional spoken form), `card` (headline, `*word*` = accent), `image` (path in the project), `prompt` (for `illustrate`), `seed`, `move` (in / out / left / right) |
| sources[] | required for facts | publication + what it supports |
| music | optional | a mood from the brand's `[music]` map |
| lead, gap, tail | optional | seconds; defaults 0.3 / 0.25 / 2.2 |
| voice | optional | overrides the brand voice. Kokoro: `voice`, `speed`, `fx`. Qwen: `engine = "qwen"`, `describe` (the voice in plain words: age, mood, accent, how polished), `seed` |
| end.tag, end.url | optional | override the brand's tagline and url |

A line without `image` keeps the previous shot; a line without `card` keeps the previous card.
Frame 0 already shows the first shot and card: the hook needs no fade-in.

Example: `example.json` (copied by `python -m shortcrew new <brand> <id>`).

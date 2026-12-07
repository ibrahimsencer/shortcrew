# Music library

Ten beds generated locally with [ACE-Step 1.5](https://github.com/ace-step/ACE-Step) (Apache-2.0) and cleaned with the
chain in `clean.txt`. They are released with this repo under MIT: use them anywhere, credit appreciated, not required.

| File | Mood | Good for |
|---|---|---|
| sparse_piano | soft, lots of space | default bed under narration |
| calm_counterpoint | calm, curious | explainers, science |
| playful_classical | light, warm | gentle humour |
| tender_nocturne | tender, melancholic | emotional turns |
| moonlit_tension | quiet tension | mystery, a twist |
| dreamy_chords | floating | space, wonder |
| dark_violin | dramatic | high stakes |
| sunset_guitar | warm | travel, nostalgia |
| funk_groove | bouncy | office comedy |
| goofy_lofi | silly | absurd humour |

**Why the cleaning chain exists.** A creator rejected early beds as "grating". Measured, those beds put 1.2–2.0 % of
their energy in 5–12 kHz; after `clean.txt` they sit at 0.5–0.6 %. The quality check fails a video at 1.1 %.
Add your own tracks to this folder or to `brands/<name>/`, then map moods to files in `brand.toml [music]`.

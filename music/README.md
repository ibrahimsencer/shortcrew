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

## Composed beds (cinescore)

Instead of a library bed, a script can ask for a score written for that video:
`"music": "cinescore:<preset>"`. Presets: `grief_to_hope`, `nostalgia`, `tension_build`, `triumph`,
`dizi_hicaz_dram`, `lofi_calm`. cinescore composes for the exact length (sections, a recurring motif, an ending
that lands on the last frame), renders it with sampled orchestral instruments and masters it to -14 LUFS.
Setup and the brief format: [cinescore/README.md](../cinescore/README.md). Set `python_music` in
`shortcrew.local.toml` if its environment is not at `cinescore/.venv`.

## The sound the creator approved (saz + darbuka)

A real saz performance with our darbuka under it: [ankara/README.md](ankara/README.md). This is a separate, experimental track:
do not use it in other projects unless the creator asks. The approved take (v8) is `ankara/darbuka.py` strokes over Freesound 115227, a shopkeeper playing bağlama; the
rendered audio is not in the repo. The saz is never synthesised or stitched from samples.
Credit: "turkish-baglama.wav by xserra, freesound.org/s/115227, CC BY 4.0" and "Doumbek by pjcohen, freesound.org, CC BY 4.0".

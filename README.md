# shortcrew

**A film crew for short videos that learns your taste.** Free, local, MIT.

You say *"make a video about why octopuses have three hearts"*. A director, writers, a script doctor, a compliance
check, a voice director, a composer, an art director, an editor and a critic do their jobs in order, hand each other
written contracts, and stop twice to ask you. The video is measured before you see it. Your verdict, in your words,
goes into a taste ledger the crew reads next time.

Most video generators stop at "the file exists". shortcrew keeps going until the video is *good by your standard*,
and it remembers what your standard is.

![The demo, frame by frame](docs/demo/overview.jpg)

**Demo:** [docs/demo/octopus-hearts.mp4](docs/demo/octopus-hearts.mp4): 25 s, made end to end on a laptop for $0.
Gouache illustrations (Z-Image-Turbo), a voice designed from a description (Qwen3-TTS: a woman from Chișinău speaking
English with a Russian accent), a local music bed, word-timed captions. Quality check: 0 errors, 0 warnings.

## What is different

| | Typical pipelines | shortcrew |
|---|---|---|
| Quality check | resolution, duration | loudness, true peak, clipping, music harshness, dead air, hook in the first 1.5 s, frozen picture, speech pace, script vs what is actually heard |
| Who judges | nobody, or a generic model | a critic agent scored against **your** past verdicts |
| Learning | none | taste ledger → rules → thresholds; a report of what separates the videos you liked from the ones you did not |
| Cost | paid APIs per video | 0: local voice, local images, local music library, headless Chrome render |
| Voices | a preset list | describe a voice in plain words; real accents by a measured method (below) |
| Your identity | a prompt | a brand kit: logo file, colours, fonts, voice, music map, red lines |

Every threshold in the check came from a real creator verdict. Example: beds a creator called "grating" put 1.2–2.0 %
of their energy in 5–12 kHz; after the cleaning chain they sit at 0.5–0.6 %. The check now fails anything above that.

**Voices people take for a person.** Describing an accent to a TTS model barely changes it (Whisper still hears 99 %
native English). shortcrew designs the voice speaking its *own* language first, clones it speaking English, and lets
you spell lines the way that speaker would say them. Measured with a Russian voice: 0.99 → 0.41 "English", every word
still understood. Captions keep the correct spelling.

## Quick start (macOS / Linux, Python 3.11+)

```bash
git clone https://github.com/<you>/shortcrew && cd shortcrew
scripts/setup.sh                                      # local envs, voice models, headless Chrome
python -m shortcrew new curio my-first                # a project from the example script
python -m shortcrew illustrate projects/curio/my-first/script.json   # Apple Silicon: local images
python -m shortcrew stills projects/curio/my-first/script.json 0 3 8 # look before you render
python -m shortcrew make projects/curio/my-first/script.json         # voice → mix → render → check → scorecard
python -m shortcrew verdict projects/curio/my-first liked "the hook landed, music too sweet"
```

With [Claude Code](https://claude.com/claude-code), open the folder and say *"make a Curio video about …"*: the
director agent runs the crew.

## Layout

```
shortcrew/         engine: config, brand kits, pipeline (voice, mix, render), providers, quality (check, taste)
formats/           one folder per format: scene.html (deterministic, seek(t)), format.md, example.json
brands/curio/      a fictional example brand kit: brand.toml, logo.svg, rules.md
music/             ten MIT beds generated locally, plus the cleaning chain
cinescore/         the composer: writes a real score for the video's exact length and renders it with sampled instruments
quality/rubrics/   how each of the five dimensions is scored, with the evidence behind it
.claude/agents/    the crew
docs/crew.md       who hands what to whom
projects/          your work (git-ignored)
```

## Engines (all local, all free)

| Job | Engine | Runs on |
|---|---|---|
| Voice | Kokoro (Apache-2.0) | anywhere |
| Designed / accented voice | Qwen3-TTS via mlx-audio (Apache-2.0) | Apple Silicon |
| Illustrations | Z-Image-Turbo via mflux (Apache-2.0) | Apple Silicon |
| Timing and checks | faster-whisper, ffmpeg | anywhere |
| Render | headless Chrome (Playwright), frame by frame | anywhere |
| Composed music | [cinescore](cinescore/README.md): music theory → MIDI → VSCO 2 CE orchestra (CC0) via sfizz | anywhere |

## Status

Stage 1 of the [roadmap](docs/roadmap.md): one format (`narrated-illustration`) end to end, the crew, the quality
loop, designed voices, composed music (`"music": "cinescore:<preset>"` in a script). Next: chat-skit, screen-recording and character formats; music generation; audio aesthetics.

## Responsible use

Voices are synthetic: disclose AI voices where a platform asks, never present one as a real person, and never imitate
a real, identifiable person's voice. Facts in scripts carry sources; the compliance agent blocks claims without one.

## License

MIT. The music in `music/` is generated by us and released under the same license.

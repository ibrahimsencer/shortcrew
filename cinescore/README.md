# cinescore

**TR:** Videolarına dizi/film kalitesinde duygusal fon müziği yazan komut satırı aracı. Müzik
kuramıyla gerçek bir partisyon (MIDI) yazar, gerçek enstrüman örnekleriyle çalar; isteğe bağlı
yapay zekâ katmanı ekler, videonun sahne kesmelerine oturtur, anlatımın altında kısar. Her parça bir
YAML "brief" dosyasından gelir, kod yazılmaz.

**EN:** A CLI that writes emotional, TV-drama / film-quality underscore for your videos. It composes
a real score (MIDI) from music theory, renders it with sampled instruments, can add an AI layer, fits
sections to the video's cuts and ducks under voice-over. Every cue comes from a YAML brief; no
cue-specific code.

## Kullanım / Usage

```bash
cinescore doctor                                  # ortam kontrolü / environment check
cinescore new my_reel_03 --preset grief_to_hope --video input/my_reel.mp4
cinescore check briefs/my_reel_03.yaml        # brief'i doğrula / validate the brief
cinescore run briefs/my_reel_03.yaml          # müziği üret / make the music (+ final.mp4 with a video)
cinescore variants triumph -n 3                   # 3 farklı motifle dene / 3 seeds, comparison table
```

Every command prints one status line, e.g.
`PASS my_reel_03 | 58.4s | -14.0 LUFS | -1.5 dBTP | sfz+acestep:texture | 0 fixes | 3 cuts → out/my_reel_03/final.mp4`.
Details go to `out/<cue>/report.json`. Stages (`fit compose render ai mix mux`) are cached by content
hash: changing only the target loudness re-runs only the mix.

Setup (one time): `python scripts/fetch_assets.py generaluser_gs sfizz_render vsco2_ce --yes` (~580 MB,
every file verified by hash).

## Hazır ayarlar / Presets

| preset | his / feel | key | palette |
|---|---|---|---|
| `grief_to_hope` | yalnızlıktan umuda / loneliness to hope, 60 s | D minor | piano, cello solo, strings, horn, harp |
| `tension_build` | gerilim tırmanışı, sert bitiş / suspense to a hit, 45 s | E minor | strings, contrabass, piano, horn, timpani |
| `nostalgia` | eski günler / warm memory, fades out, 50 s | G major | piano, harp, flute, strings, cello |
| `triumph` | zafer / an earned victory, 50 s | B♭ major | strings, horn, trumpet, timpani, harp |
| `dizi_hicaz_dram` | Türk dizisi dramı / Turkish TV drama, unresolved, 60 s | D hicaz | English horn (for ney), strings, piano, contrabass, frame drum |
| `lofi_calm` | sakin lofi yatağı / calm lofi-style bed, 60 s | F major | upright piano, pizzicato bass, strings, harp |

Limits: no ney or kanun in the libraries (an English horn stands in) and no drum kit (`lofi_calm` is a calm
piano bed with plucked bass, not a beat). Each stem is level-matched before mixing.

### Üslup / style (`style: auto | richter | isikli | none`)

Two composers' habits, written as rules (techniques only, no melodies or recordings are copied):
- **richter** (after Max Richter): a chord lasts two bars, the melody leaves space, sparse piano, long overlapping strings. Stillness, grief, memory.
- **isikli** (after Toygar Işıklı): a chord a bar, flowing piano, grace notes leaning into long notes (always on in makam keys), low-string ostinato under tension, violins doubling the melody at the peak.
- **auto** (default) picks per section from its feel: quiet feels get richter, tension/dread/rise/triumph and any section at intensity ≥ 0.75 get isikli. `score.json` records each section's style.

## Brief

```yaml
cue: my_reel_03
duration: auto            # "auto" = the video's length, or seconds
video: input/my_reel.mp4   # optional
voiceover: input/vo.wav   # optional; "video" = the video's own sound. Music ducks 18 dB under speech
emotion_arc:              # at = % of the length, or cut:N = the Nth hard scene cut
  - {at: 0,     feel: fragile, intensity: 0.2}
  - {at: cut:1, feel: longing, intensity: 0.5}
  - {at: 70,    feel: hope,    intensity: 0.9}
  - {at: 90,    feel: release, intensity: 0.3}
key: D minor              # or a makam: "D hicaz", "D nihavent", ...
tempo: auto               # with a video, auto fits the bars to the cuts
palette: [piano, cello_solo, strings, horn, harp]
avoid: [drums, synth, vocals]
ending: resolved          # resolved | unresolved | hard_stop | fade
ai_layer: none            # none | texture | full | reorchestrate (non-commercial)
seed: 7
target: youtube           # youtube / reels -14 LUFS, web -16, podcast_bed -23
```

Feels: calm, fragile, grief, longing, nostalgia, warmth, mystery, tension, dread, hope, rise, triumph,
release, resolve.

## Nasıl çalışır / How it works

1. **Compose (Engine A):** one motif per cue, varied (sequence, inversion, fragmentation, answer) and stated
   in at least 3 sections; progressions per feel; no parallel 5ths/8ves between the outer voices; the
   melody moves piano → solo voice → strings as intensity rises; breaths and ritardandi at phrase ends.
2. **Render:** the VSCO 2 CE orchestra (CC0) through sfizz, strings split by register like a real section.
   Instruments or notes VSCO lacks come from GeneralUser GS (SF2). Never pure oscillators.
3. **AI layer (optional):** the local ACE-Step 1.5 server. `texture` = an ambient bed in the score's key,
   15 dB under it. `full` = an ACE-Step take is the music (Engine A's motif is not layered on it).
   Every take is measured: ≤2 semitones off → pitch-shifted; further off or looping → new seed (max 2);
   otherwise the cue continues without it, with a note. No GPU or no server → skipped with a note
   (`--ai-device cpu` forces a slow CPU run). A 60 s bed takes ~1.5 min per try on an M-series Mac.
4. **Video fit:** hard cuts found with ffmpeg; each section gets whole bars and its own tempo so it starts
   exactly on its time. Soft transitions (fades, animation on white) are not detected: give those times
   as percents. `cinescore fit brief.yaml` prints the plan.
5. **Mix + master:** hall reverb per instrument family, gentle bus EQ/compression, loudness to the target,
   true peak ≤ −1 dBTP; voice-over ducking is measured (E_MASK: music ≥10 dB under the voice).
6. **Mux:** the picture stream is copied untouched; the MP4's own audio is checked again.

## Kalite kontrolü / QA

`cinescore check out/<cue>/final.wav --json`, and every `run`, measures E_SILENT, E_CLIP, E_LUFS, E_DUR (also
on the MP4), E_RANGE, E_SYNTH, E_PHASE, E_MASK (with voice-over), E_KEY and E_REPEAT (with an AI layer).
Failures are repaired automatically (at most 2 rounds). `report.json` lists metrics, fixes, timings and the
renderer/model used. `cinescore variants` skips seeds whose motif repeats an earlier variant.

## Lisanslar / Licences

Renders are commercial by default (meant for published, monetized videos); anything non-commercial is refused unless
`--non-commercial` is given. Each asset's licence is recorded in `assets/manifest.json`:
VSCO 2 CE CC0 · GeneralUser GS free for commercial music · sfizz BSD-2 · ACE-Step 1.5 MIT (weights too) ·
MusicGen weights CC-BY-NC (not downloaded).

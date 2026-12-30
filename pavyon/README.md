# Pavyon Card

A parody bank ad, vertical, about two minutes, in Turkish. Everybody in it is dead serious.

| File | What it does |
|---|---|
| `film/lines.txt` | the script, one line per spoken line, with the voice settings (`id\|seeds\|exaggeration\|cfg\|temperature\|reference\|text`) |
| `say.py` | speaks the lines with Chatterbox Multilingual (MIT) on the CPU, several takes each |
| `film/plan.py` | picks the best take of each line (Whisper), sets the timing and the captions in `timeline.json` |
| `film/art.js`, `film/scenes.js` | the cartoon: characters, and each scene as a function of time |
| `card.js` | the card in 3D (three.js), two-way sequins that flip to show the logo |
| `film/render.mjs` | draws the scenes, `film/still.mjs` a contact sheet (`roportaj:2 puan:5 ...`) |
| `film/sound.py` | voices, room tones, effects made from numpy, music |

```
npm i; export NODE_PATH=$(npm root -g)
python say.py 0/1 < film/lines.txt; python film/plan.py VOICE_DIR; node film/render.mjs OUT; python film/sound.py VOICE_DIR SAZ_DIR OUT/film.wav; sh film/join.sh OUT OUT/film.wav film.mp4
```

**Voices.** The bank is Chatterbox's own voice; Kemal is the same voice slowed to 0.84 and used as the reference; Nermin, the
announcer and Rıza start from Kokoro (Apache-2.0) voices reading Turkish. No real person's voice.

**Music.** The saz and darbuka are the approved v8 take: `music/ankara` at commit 5512d74, `eslik.py saz.mp3 v8.mp3 --kit kit --solo darb.mp3`
over Freesound 115227. The other beds are from `music/`. Credit when publishing: "turkish-baglama.wav by xserra, freesound.org/s/115227,
CC BY 4.0" and "Doumbek by pjcohen, freesound.org, CC BY 4.0".

# Yaban mersinli pizza (Remotion)

60-second vertical short (1080x1920, 30 fps, 65 s): a kid notices things all day, every noticed thing becomes a
puzzle piece in his backpack; at night only the four pieces that belong together click, he sees a blueberry pizza,
writes the recipe while making it, eats it, and his mother falls for it too. Cold open: the bite, then a rewind.

- `src/config.ts`: the one place for timings, pieces, captions, notebook lines, sound and music cues.
- `src/scenes/`: one component per scene (S0 open … S7 end). `src/lib/`: figure (kid + adults), puzzle, pizza, sets.
- `scripts/make_sfx.py`: every sound synthesized with numpy (glockenspiel/marimba/bell modal synthesis,
  Karplus-Strong harp, foley, ambience beds). `scripts/get_music.sh`: copies four beds from `shortcrew/music` (MIT).

```
npm install
./scripts/get_music.sh            # optional: without it the video renders with sfx only
python3 scripts/make_sfx.py
node scripts/render.mjs stills 3,9,16   # look first
node scripts/render.mjs                  # -> out/yaban-mersinli-pizza.mp4 (-16 LUFS master)
```

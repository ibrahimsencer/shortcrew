# Puzzle & pide (Remotion)

60 s, 1080x1920, 30 fps stick-figure story. Everything is drawn in code (SVG); no images.

- **Edit here:** `src/config.ts` — colours, piece order, captions, scene timings, sound-effect cues, music volume.
- Scenes: `src/scenes/S1Morning.tsx` … `S8Closing.tsx`. Shared drawing: `src/lib/` (stick figure, puzzle pieces, icons, cloud, sets).

```bash
npm install
npm run music     # 60 s ambient bed from ../../music (MIT, ACE-Step). Any calm track: bash scripts/make_music.sh <file>
npm run sfx       # synthesises public/sfx/*.wav (numpy only)
npm run render    # out/puzzle-pide.mp4 (mastered to -16 LUFS, -1.5 dBTP)
node scripts/render.mjs stills 3,9,16   # check frames -> out/stills/
npm run studio    # live preview
```

No `public/music/ambient.m4a` → the video renders without music (sound effects only).

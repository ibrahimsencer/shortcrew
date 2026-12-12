// node scripts/render.mjs                 -> out/yaban-mersinli-pizza.mp4 (+ loudness mastering)
// node scripts/render.mjs stills 3,9,16   -> out/stills/t03.png ... (seconds)
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const out = path.join(root, 'out');
fs.mkdirSync(out, {recursive: true});

const chrome = process.env.REMOTION_CHROME ?? '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const browserExecutable = fs.existsSync(chrome) ? chrome : null;

// no music file -> silent bed (sound effects still play)
const music = fs.existsSync(path.join(root, 'public/music/playful.m4a'));
const sfxOk = fs.existsSync(path.join(root, 'public/sfx/bigclick.wav'));
if (!sfxOk && process.argv[2] !== 'stills') {
  console.log('sfx missing -> generating');
  execFileSync('python3', [path.join(root, 'scripts/make_sfx.py')], {stdio: 'inherit'});
}
const inputProps = {music};
console.log(`music: ${music ? 'on' : 'off (silent bed)'}`);

const serveUrl = await bundle({entryPoint: path.join(root, 'src/index.ts')});
const composition = await selectComposition({serveUrl, id: 'BlueberryPizza', inputProps, browserExecutable});

if (process.argv[2] === 'stills') {
  const secs = (process.argv[3] ?? '3,9,16,22,28,35,40,44,52,58').split(',').map(Number);
  const dir = path.join(out, 'stills');
  fs.mkdirSync(dir, {recursive: true});
  for (const s of secs) {
    const file = path.join(dir, `t${String(s).padStart(2, '0')}.png`);
    await renderStill({serveUrl, composition, frame: Math.round(s * composition.fps), output: file, inputProps, browserExecutable});
    console.log(file);
  }
} else {
  const raw = path.join(out, 'raw.mp4');
  await renderMedia({
    serveUrl,
    composition,
    codec: 'h264',
    crf: 18,
    pixelFormat: 'yuv420p',
    audioBitrate: '192k',
    outputLocation: raw,
    inputProps,
    browserExecutable,
    concurrency: Number(process.env.CONCURRENCY ?? 4),
    onProgress: ({progress}) => { const p = Math.round(progress * 10); if (p !== globalThis.__p) { globalThis.__p = p; console.log(`${p * 10}%`); } },
  });
  // master the mix: -16 LUFS, true peak -1.5 dBTP (two-pass loudnorm), video stream copied
  const final = path.join(out, 'yaban-mersinli-pizza.mp4');
  let m = {};
  try {
    m = JSON.parse(execFileSync('bash', ['-c', `ffmpeg -hide_banner -i "${raw}" -af loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p'`]).toString());
  } catch {}
  const af = m.input_i
    ? `loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=${m.input_i}:measured_TP=${m.input_tp}:measured_LRA=${m.input_lra}:measured_thresh=${m.input_thresh}:offset=${m.target_offset}:linear=true,aresample=48000`
    : 'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000';
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', raw, '-c:v', 'copy', '-af', af, '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', final], {stdio: 'inherit'});
  console.log(`\n${final}`);
}

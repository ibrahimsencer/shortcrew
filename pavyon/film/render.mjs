// node render.mjs OUT_DIR [scene ...] : draws the scenes frame by frame at 30 fps into OUT_DIR/<scene>.mp4
import { serve, launch } from './page.mjs'; import { readFile, mkdir } from 'node:fs/promises'; import { spawn } from 'node:child_process'; import { once } from 'node:events'; import { join } from 'node:path';
const [, , dir, ...only] = process.argv, T = JSON.parse(await readFile(join(import.meta.dirname, 'timeline.json'))), { port, close } = await serve(), b = await launch(), W = 4; await mkdir(dir, { recursive: true });
const word = (s, w) => s.lines[0].words.find(x => x[0].toLocaleLowerCase('tr').startsWith(w))?.[1];
const CARD = { kart: s => ({ url: 'card.html?bare=1', t: t => t - (word(s, 'türk') ?? 3) + .3 }), paket: s => ({ url: `card.html?h=${((word(s, 'batt') ?? 2.2) + 2.75).toFixed(2)}`, t: t => t + 2.9 }) };
for (const s of T.scenes) {
  if (only.length && !only.includes(s.id)) continue;
  const N = Math.round(s.dur * 30), shots = Array(N), card = CARD[s.id]?.(s), t0 = Date.now(); let next = 0;
  await Promise.all([...Array(W)].map(async () => {
    const p = await b.newPage({ viewport: { width: 1080, height: 1920 } }); p.on('pageerror', e => { console.log(s.id, 'ERR', e.message); process.exitCode = 1; });
    await p.goto(`http://localhost:${port}/${card ? card.url : 'film/film.html?scene=' + s.id}`); await p.waitForFunction('window.ready', { timeout: 60000 });
    if (card) await p.evaluate(() => { const d = document.createElement('div'); d.id = 'cap'; document.body.append(d); });
    while (next < N) { const i = next++; if (card) await p.evaluate(([t, c]) => { window.frame(t); document.getElementById('cap').textContent = c; }, [card.t(i / 30), s.id === 'kart' ? s.caps.find(k => i / 30 >= k.a && i / 30 < k.b)?.text ?? '' : '']); else await p.evaluate(i => window.frame(i), i); shots[i] = await p.screenshot({ type: 'jpeg', quality: 93 }); }
    await p.close();
  }));
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', '30', '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', join(dir, s.id + '.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (const x of shots) if (!ff.stdin.write(x)) await once(ff.stdin, 'drain'); ff.stdin.end(); await once(ff, 'close'); console.log(s.id, N, 'frames', ((Date.now() - t0) / 1000).toFixed(0) + ' s');
}
await b.close(); close();

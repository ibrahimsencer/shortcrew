// node clip.mjs page.html out.mp4 seconds [voice.wav] : renders window.frame(t, mouth) at 30 fps; the mouth follows the voice
import { createServer } from 'node:http'; import { readFile } from 'node:fs/promises'; import { execFileSync, spawn } from 'node:child_process'; import { createRequire } from 'node:module'; import { extname, join } from 'node:path'; import { once } from 'node:events';
const { chromium } = createRequire(import.meta.url)('playwright'), FPS = 30, [, , page_, out, secs, wav] = process.argv;
const mime = { '.html': 'text/html', '.js': 'text/javascript', '.woff2': 'font/woff2' };
const srv = createServer(async (r, s) => { try { const p = new URL(r.url, 'http://x').pathname; const b = await readFile(join(import.meta.dirname, decodeURIComponent(p))); s.writeHead(200, { 'content-type': mime[extname(p)] || 'application/octet-stream' }); s.end(b); } catch { s.writeHead(404).end(); } }).listen(0);
let amp = [];
if (wav) { const b = execFileSync('ffmpeg', ['-v', 'error', '-i', wav, '-ac', '1', '-ar', '24000', '-f', 'f32le', '-'], { maxBuffer: 1 << 28 }), a = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); for (let i = 0; i < a.length; i += 800) { let e = 0; for (const x of a.subarray(i, i + 800)) e += x * x; amp.push(Math.sqrt(e / 800)); } const m = Math.max(...amp); amp = amp.map(x => x / m); }
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const N = Math.round(secs * FPS), W = 3, shots = Array(N);
await Promise.all([...Array(W).keys()].map(async w => {
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } }); p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto(`http://localhost:${srv.address().port}/${page_}`); await p.waitForFunction('window.ready', { timeout: 60000 });
  for (let i = w; i < N; i += W) { await p.evaluate(([t, a]) => window.frame(t, a), [i / FPS, amp[i] ?? 0]); shots[i] = await p.screenshot({ type: 'jpeg', quality: 95 }); }
}));
await b.close(); srv.close();
const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', FPS, '-i', '-', '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
for (const s of shots) if (!ff.stdin.write(s)) await once(ff.stdin, 'drain'); ff.stdin.end(); await once(ff, 'close');

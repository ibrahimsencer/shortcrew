// node still.mjs out.png scene:second ... : a contact sheet, 4 a row
import { serve, launch } from './page.mjs'; import { execFileSync } from 'node:child_process';
const [, , out, ...want] = process.argv, { port, close } = await serve(), b = await launch(), n = [];
await Promise.all([0, 1, 2].map(async w => { const p = await b.newPage({ viewport: { width: 1080, height: 1920 } }); p.on('pageerror', e => console.log(want[w], 'ERR', e.message)); p.on('console', m => m.type() === 'error' && console.log(m.text()));
  for (let i = w; i < want.length; i += 3) { const [s, t] = want[i].split(':'); await p.goto(`http://localhost:${port}/film/film.html?scene=${s}&f=${Math.round(t * 30)}`); await p.waitForFunction('window.ready', { timeout: 15000 }).catch(() => console.log(want[i], 'not ready')); n[i] = `${out}.${i}.jpg`; await p.screenshot({ path: n[i], type: 'jpeg', quality: 88 }); } }));
await b.close(); close(); const c = Math.min(want.length, 5);
execFileSync('ffmpeg', ['-v', 'error', '-y', ...n.flatMap(f => ['-i', f]), '-filter_complex', n.map((_, i) => `[${i}]scale=400:-1[a${i}];`).join('') + n.map((_, i) => `[a${i}]`).join('') + `xstack=inputs=${n.length}:layout=${n.map((_, i) => `${(i % c) * 400}_${(i / c | 0) * 711}`).join('|')}:fill=black`, '-frames:v', '1', out]); execFileSync('rm', n);

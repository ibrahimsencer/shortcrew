// node shot.mjs "card.html?flip=1" out.png [scale]
import { createServer } from 'node:http'; import { readFile } from 'node:fs/promises'; import { createRequire } from 'node:module'; import { extname, join } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const mime = { '.html': 'text/html', '.js': 'text/javascript', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.png': 'image/png' };
const srv = createServer(async (r, s) => { try { const p = new URL(r.url, 'http://x').pathname; const b = await readFile(join(import.meta.dirname, decodeURIComponent(p))); s.writeHead(200, { 'content-type': mime[extname(p)] || 'application/octet-stream' }); s.end(b); } catch { s.writeHead(404).end(); } }).listen(0);
const [, , page_, out, scale] = process.argv;
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: +(scale || 1) });
p.on('pageerror', e => console.log('ERR', e.message)); p.on('console', m => m.type() === 'error' && console.log(m.text()));
await p.goto(`http://localhost:${srv.address().port}/${page_}`); await p.waitForFunction('window.ready', { timeout: 60000 });
await p.screenshot({ path: out }); await b.close(); srv.close();

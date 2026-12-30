// The Pavyon Card in 3D: a real card's proportions (85.6 x 54 mm), covered in two-way sequins that flip to show the logo.
import * as THREE from 'three';
const W = 85.6, H = 53.98, T = 0.9, R = 3.2;
const q = new URLSearchParams(location.search);
if (q.has('bare')) document.getElementById('ui').remove();
await Promise.all(['60px Neon', '800 40px RH', '40px Num'].map(f => document.fonts.load(f, 'Pavyon 0123 şğı')));

const canvas = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); return c; };
const tex = (c, srgb = true) => { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
const rand = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();

const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, preserveDrawingBuffer: true });
renderer.setSize(1080, 1920, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1080 / 1920, 1, 2000);
cam.position.set(0, 0, 400);

// Stage: a velvet curtain, out of focus, with one follow-spot on it.
scene.background = tex(canvas(540, 960, (g, w, h) => {
  for (let x = 0; x < w; x++) {
    const f = .5 + .5 * Math.sin(x / 15 + 1.7 * Math.sin(x / 47)), k = .25 + .75 * f * f;
    g.fillStyle = `rgb(${84 * k},${8 * k},${22 * k})`; g.fillRect(x, 0, 1, h);
  }
  let r = g.createRadialGradient(w * .52, h * .56, 30, w * .5, h * .56, 520);
  r.addColorStop(0, 'rgba(255,120,80,.34)'); r.addColorStop(.4, 'rgba(150,20,40,.10)'); r.addColorStop(1, 'rgba(8,0,5,.90)');
  g.fillStyle = r; g.fillRect(0, 0, w, h);
  r = g.createLinearGradient(0, 0, 0, h); r.addColorStop(0, 'rgba(10,1,6,.55)'); r.addColorStop(.4, 'rgba(10,1,6,0)'); r.addColorStop(.72, 'rgba(10,1,6,0)'); r.addColorStop(1, 'rgba(10,1,6,.92)');
  g.fillStyle = r; g.fillRect(0, 0, w, h);
}));

// Studio light the metal reflects: a few soft boxes and a row of stage bulbs.
{
  const s = new THREE.Scene(); s.background = new THREE.Color(0x3a1016);
  const box = (x, y, z, w, h, c, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  box(-6, 7, 6, 7, 3, 0xfff1dc, 9); box(8, 2, 5, 2, 8, 0xffb27a, 7); box(-8, -3, 4, 2, 6, 0xff3348, 5); box(0, -8, 5, 9, 2, 0xffd9a0, 3);
  for (let i = 0; i < 9; i++) box(-8 + i * 2, 4.5, 9, .5, .5, 0xffe3b0, 26);
  const p = new THREE.PMREMGenerator(renderer); scene.environment = p.fromScene(s, .02).texture;
}
const key = new THREE.SpotLight(0xffe9cf, 260000, 0, .5, .6); key.position.set(-110, 190, 300); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.camera.near = 100; key.shadow.camera.far = 600; key.shadow.bias = -.0006; scene.add(key, key.target);

const card = new THREE.Group(); scene.add(card);
const outline = (w, h, r) => { const s = new THREE.Shape(), x = -w / 2, y = -h / 2; s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0); s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2); s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI); s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5); return s; };
const gold = new THREE.MeshPhysicalMaterial({ color: 0xf2bd62, metalness: 1, roughness: .24 });
const lacquer = new THREE.MeshPhysicalMaterial({ color: 0x6a0419, metalness: .15, roughness: .5, envMapIntensity: .3, clearcoat: .12, clearcoatRoughness: .06 });
const slab = new THREE.Mesh(new THREE.ExtrudeGeometry(outline(W, H, R), { depth: T, bevelEnabled: true, bevelThickness: .12, bevelSize: .12, bevelSegments: 3, curveSegments: 16 }), [lacquer, gold]);
slab.position.z = -T; slab.castShadow = slab.receiveShadow = true; card.add(slab);

// Sequins. The mask says which ones show their gold side.
const S = .80, cols = Math.ceil(W / S), rows = Math.ceil(H / (S * .87));
const mask = canvas(cols * 8, rows * 8, (g, w, h) => { g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = `${h * .56}px Neon`; g.save(); g.translate(w * .5, h * .40); g.fillText('Pavyon', 0, 0); g.lineWidth = 6; g.strokeStyle = '#fff'; g.strokeText('Pavyon', 0, 0); g.restore(); });
const mdata = mask.getContext('2d').getImageData(0, 0, mask.width, mask.height).data;
const lit = (u, v) => mdata[(Math.min(mask.height - 1, v * mask.height | 0) * mask.width + Math.min(mask.width - 1, u * mask.width | 0)) * 4 + 3] / 255;
const list = [];
for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
  const x = -W / 2 + (i + (j % 2 ? .5 : 0) + .3) * S, y = H / 2 - (j + .55) * S * .87;
  const dx = Math.max(Math.abs(x) - (W / 2 - R), 0), dy = Math.max(Math.abs(y) - (H / 2 - R), 0);
  if (Math.hypot(dx, dy) > R - .55 || Math.abs(x) > W / 2 - .55 || Math.abs(y) > H / 2 - .5) continue;
  const v = (H / 2 - y) / H, fade = 1 - THREE.MathUtils.smoothstep(v, .44, .66);
  const u = (x + W / 2) / W, on = lit(u, v) > .5;
  const near = !on && [0, 1, 2, 3, 4, 5, 6, 7].some(n => lit(Math.min(1, Math.max(0, u + Math.cos(n * .785) * 1.35 / W)), Math.max(0, v + Math.sin(n * .785) * 1.35 / H)) > .5);
  if (!on && rand() > fade) continue;               // the cloth thins out towards the number, so the number reads
  list.push({ x, y, on, near, k: on ? 1 : .55 + .45 * fade, a: rand() - .5, b: rand() - .5, d: x / W + .5 + (rand() - .5) * .12 });
}
const disc = new THREE.CylinderGeometry(S * .60, S * .60, .05, 14); disc.rotateX(Math.PI / 2);
const sequins = new THREE.InstancedMesh(disc, new THREE.MeshPhysicalMaterial({ metalness: .82, roughness: .24 }), list.length);
sequins.castShadow = sequins.receiveShadow = true; card.add(sequins);
const O = new THREE.Object3D(), red = new THREE.Color(0xc20f30), au = new THREE.Color(0xffd27a), col = new THREE.Color();
const flip = t => { list.forEach((s, i) => {          // t: 0 all red, 1 the logo is out
  const p = s.on ? THREE.MathUtils.smoothstep(t * 1.5, s.d, s.d + .28) : 0;
  O.position.set(s.x, s.y, .28 + (s.on ? .18 * p + .5 * Math.sin(p * Math.PI) : 0));
  O.rotation.set(-.12 + s.a * (s.on ? .24 : .40) + p * Math.PI * .999 + p * .12, s.b * (s.on ? .2 : .34), 0); O.scale.setScalar(s.k); O.updateMatrix(); sequins.setMatrixAt(i, O.matrix);
  sequins.setColorAt(i, col.copy(p > .5 ? au : red).multiplyScalar((.9 + s.b * .3) * (s.near ? 1 - .82 * THREE.MathUtils.smoothstep(t * 1.5, s.d, s.d + .28) : 1)));
}); sequins.instanceMatrix.needsUpdate = sequins.instanceColor.needsUpdate = true; };
flip(+(q.get('flip') ?? 1));

// Print, relief and chip: flat planes just above the lacquer.
const px = 24, plate = (w, h, x, y, z, draw, mat) => { const c = canvas(w * px, h * px, g => { g.scale(px, px); draw(g, w, h); }); const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat(c)); m.position.set(x, y, z); m.receiveShadow = true; card.add(m); return m; };
const foil = c => new THREE.MeshPhysicalMaterial({ color: 0xffd992, metalness: 1, roughness: .28, alphaMap: tex(alpha(c), false), transparent: true, bumpMap: tex(c, false), bumpScale: 3, emissive: 0x6b4413, emissiveIntensity: .75 });
const alpha = c => canvas(c.width, c.height, (g, w, h) => { g.fillStyle = '#000'; g.fillRect(0, 0, w, h); g.drawImage(c, 0, 0); });
const relief = (w, h, x, y, draw) => {               // embossed: a dark offset copy below, foil on top
  plate(w, h, x + .16, y - .2, .10, draw, c => new THREE.MeshBasicMaterial({ color: 0x120006, alphaMap: tex(alpha(c), false), transparent: true, opacity: .8 }));
  for (let k = 0; k < 4; k++) plate(w, h, x, y, .14 + k * .09, draw, foil);
};
const word = (str, font, size, ls = 0, align = 'left') => (g, w, h) => { g.fillStyle = '#fff'; g.font = font.replace('$', size); g.textAlign = align; g.textBaseline = 'middle'; g.letterSpacing = ls + 'px'; g.fillText(str, .3, h * .54); g.lineWidth = size * .045; g.strokeStyle = '#fff'; g.lineJoin = 'round'; g.strokeText(str, .3, h * .54); };
relief(74, 7, 0, -12.6, word('1000 2000 4000 8000', '$px Num', 6.9, .02));
relief(40, 5, -17, -21.6, word('KEMAL T.', '$px Num', 4.3, .3));
relief(22, 5, 13.4, -21.6, word('05:00', '$px Num', 4.3, .1));
const ink = c => new THREE.MeshBasicMaterial({ map: tex(c), transparent: true });
plate(12, 4, -1.6, -21.2, .12, g => { g.fillStyle = '#e9bfa0'; g.font = '700 1.45px RH'; g.fillText('SON', 0, 1.7); g.fillText('KULLANMA', 0, 3.3); }, ink);
// Fruit-plate emblem of Pavyon Point: a fan of slices.
plate(14, 9, 33.6, -19.2, .14, g => { g.translate(7, 7.4); for (let i = 0; i < 7; i++) { g.save(); g.rotate((i - 3) * .42); g.beginPath(); g.moveTo(0, -1.5); g.arc(0, 0, 6.3, -Math.PI / 2 - .17, -Math.PI / 2 + .17); g.closePath(); g.fillStyle = '#fff'; g.fill(); g.restore(); } g.beginPath(); g.arc(0, 0, 1.05, 0, 7); g.fill(); }, foil);

plate(12.6, 9.6, -30.4, -2.6, .8, (g, w, h) => {
  g.beginPath(); g.roundRect(0, 0, w, h, 1.7); g.fillStyle = '#e9b75c'; g.fill(); g.strokeStyle = '#6d4311'; g.lineWidth = .22;
  g.beginPath(); g.roundRect(4.1, 2.5, 4.4, 4.6, 1.1); g.stroke();
  for (const y of [3.3, 6.3]) { g.beginPath(); g.moveTo(0, y); g.lineTo(4.1, y); g.moveTo(8.5, y); g.lineTo(w, y); g.stroke(); }
  g.beginPath(); g.moveTo(6.3, 0); g.lineTo(6.3, 2.5); g.moveTo(6.3, 7.1); g.lineTo(6.3, h); g.stroke();
}, c => new THREE.MeshPhysicalMaterial({ map: tex(c), metalness: .9, roughness: .3, transparent: true, bumpMap: tex(c, false), bumpScale: 2 }));

const pose = (rx, ry, rz, x, y, k) => { card.rotation.set(rx, ry, rz); card.position.set(x, y, 0); card.scale.setScalar(k); renderer.render(scene, cam); };
const n = (k, d) => +(q.get(k) ?? d);
pose(n('rx', -.30), n('ry', .36), n('rz', .20), n('x', 0), n('y', -8), n('s', 1));
// The reveal: close on the red cloth, the wave of gold runs across, then the card settles into the pack shot.
window.frame = t => {
  const m = THREE.MathUtils, e = m.smootherstep(t, 1.3, 3.0), L = (a, b) => a + (b - a) * e;
  flip(m.clamp((t - .5) / 1.9, 0, 1));
  pose(L(-.55, -.30) + .03 * Math.sin(t), L(-.42, .36) + .05 * Math.sin(t * .8), L(-.34, .20), L(10, 0), L(0, -8), L(1.9, 1));
  const ui = document.getElementById('ui'); if (ui) { const s = (sel, at) => { const v = m.smoothstep(t, at, at + .35), el = ui.querySelector(sel); el.style.opacity = v; el.style.translate = `0 ${(1 - v) * 40}px`; }; s('.sub', 2.5); s('h1', n('h', 3.3)); s('.foot', 2.5); s('.seal', n('h', 3.3) + .7); }
};
if (q.has('t')) window.frame(+q.get('t'));
window.ready = true;

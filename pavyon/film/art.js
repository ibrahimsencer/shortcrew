// Ink-outlined cartoon parts. Everything is a function of its arguments and returns SVG text, so a frame depends only on time.
export const I = '#2a1c14', CREAM = '#fbeedd', GOLD = '#f2bd62', SKIN = '#e5a97f', SKIN2 = '#d99a72', VEL = '#5c0a1c';
export const P = (d, f = 'none', w = 9, x = '') => `<path d="${d}" fill="${f}" stroke="${I}" stroke-width="${w}" ${x}/>`;
export const G = (t, ...b) => `<g transform="${t}">${b.join('')}</g>`;
export const R = (x, y, w, h, f, r = 0, x2 = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${f}" ${x2}/>`;
export const TX = (s, x, y, size, f = '#fff', o = {}) => `<text x="${x}" y="${y}" font-size="${size}" fill="${f}" font-family="${o.font || 'RH'}" font-weight="${o.w || 800}" text-anchor="${o.a || 'middle'}" letter-spacing="${o.ls || 0}" ${o.x || ''}>${s}</text>`;
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, k) => a + (b - a) * k;
export const ss = (t, a, b) => { const k = clamp((t - a) / (b - a)); return k * k * (3 - 2 * k); };
export const pop = (t, a, d = .45) => { const k = clamp((t - a) / d); return k <= 0 ? 0 : 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2; };   // lands with a small overshoot
export const rnd = n => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
export const limb = (pts, w, f) => { const d = 'M' + pts.map(p => p.map(v => v.toFixed(1)).join(' ')).join(' L'); return `<path d="${d}" fill="none" stroke="${I}" stroke-width="${w + 16}"/><path d="${d}" fill="none" stroke="${f}" stroke-width="${w}"/>`; };
export const joint = (x1, y1, x2, y2, a, b, side) => { const dx = x2 - x1, dy = y2 - y1, d = Math.min(Math.hypot(dx, dy), a + b - 1), k = (a * a - b * b + d * d) / (2 * d), h = Math.sqrt(Math.max(0, a * a - k * k)) * side, L = Math.hypot(dx, dy) || 1; return [x1 + dx / L * k - dy / L * h, y1 + dy / L * k + dx / L * h]; };
const HAIR = '#35261f';
const mouth = (m, y = 1040) => { const d = clamp(m * 1.5); return P(`M${-46 + d * 8} ${y} q${46 - d * 8} ${-10 - d * 4} ${92 - d * 16} 0 q${-46 + d * 8} ${8 + d * 74} ${-92 + d * 16} 0z`, '#5b1f1c', 10); };
const eye = (k, look, blink, lid, c = SKIN) => {
  const x = k * 92; if (blink) return P(`M${x - 54} 806 q54 18 108 0`, 'none', 9);
  return P(`M${x - 56} 800 q56 -52 112 0 q-56 44 -112 0z`, '#fff', 9) + `<circle cx="${x + look[0]}" cy="${800 + look[1]}" r="20" fill="${I}"/><circle cx="${x + look[0] + 7}" cy="${793 + look[1]}" r="6" fill="#fff"/>` + P(`M${x - 60} 796 q60 -58 120 0 q-60 ${-22 + lid * 34} -120 0z`, '#d0926a', 8);
};

export const kemalHead = ({ m = 0, look = [6, 0], blink = false, lid = 0, brow = [0, 0], pencil = true, chew = 0 } = {}) =>
  P('M-206 800 q-52 -10 -48 52 q6 66 60 60z', SKIN2, 11) + P('M206 800 q52 -10 48 52 q-6 66 -60 60z', SKIN2, 11) +
  P('M-204 700 q0 -190 204 -190 q204 0 204 190 v170 q-4 270 -204 290 q-200 -20 -204 -290z', SKIN, 12) +
  P('M-210 790 q-24 -270 120 -300 q-16 40 10 62 q100 -44 190 6 q90 20 96 232 q-34 -30 -40 -100 q-14 -58 -70 -62 q-120 22 -214 -16 q-50 40 -56 100 q-4 50 -36 78z', HAIR, 10) +
  P('M-120 640 q120 -26 240 0', 'none', 6, 'opacity=".5"') +
  [-1, 1].map(k => eye(k, look, blink, lid) + P(`M${k * 92 - 48} 846 q48 26 96 0`, 'none', 6, 'opacity=".6"')).join('') +
  G(`translate(0 ${-brow[0]})`, P('M-160 734 q60 -44 134 -10 l-2 26 q-70 -26 -126 6z', HAIR, 6)) + G(`translate(0 ${-brow[1]})`, P('M160 712 q-60 -48 -134 -8 l2 26 q70 -30 126 4z', HAIR, 6)) +
  P('M-14 810 q-46 100 -34 120 q48 34 96 0 q12 -20 -34 -120', '#dd9b70', 9) +
  G(`translate(0 ${chew * 7 - clamp(m) * 5})`, P('M-134 1006 q20 -66 134 -58 q114 -8 134 58 q-66 -22 -134 -10 q-68 -12 -134 10z', HAIR, 9)) + G(`translate(${chew * 8} 0)`, mouth(m)) + P('M-34 1076 q34 12 68 0', 'none', 6, 'opacity=".5"') +
  [...Array(26).keys()].map(i => { const a = .35 + i / 25 * 2.44; return `<path d="M${Math.cos(a) * 168} ${965 + Math.sin(a) * 160} l3 9" stroke="#8a5a3c" stroke-width="5"/>`; }).join('') +
  (pencil ? G('translate(214 780) rotate(-62)', P('M-90 -11 h150 v22 h-150z', '#e0a52c', 8), P('M60 -11 l34 11 l-34 11z', '#f0d2a6', 7)) : '');

export const kemal = (o = {}) =>                                    // bust, centred on x = 0, eyes at y = 800
  P('M-330 1980 q-20 -620 150 -700 q80 -34 180 -34 q100 0 180 34 q170 80 150 700z', '#7b8f63', 11) +
  P('M-330 1980 q-30 -580 128 -688 q-10 300 -40 688z', '#e9e3d2', 11) + P('M330 1980 q30 -580 -128 -688 q10 300 40 688z', '#e9e3d2', 11) +
  P('M-120 1240 L0 1440 L120 1240z', '#e9e3d2', 10) + P('M-86 1120 h172 v150 q-86 90 -172 0z', SKIN2, 11) +
  P('M-86 1240 L-150 1262 L-92 1372 L0 1290 L92 1372 L150 1262 L86 1240 Q0 1330 -86 1240z', '#f6f1e4', 10) +
  [...Array(11).keys()].map(i => P(`M-190 ${1470 + i * 46} q190 30 380 0`, 'none', 5, 'opacity=".28"')).join('') +
  G('translate(-116 1560)', P('M-58 0 h116 v120 q-58 26 -116 0z', '#6d8057', 8), P('M-28 -60 h18 v64 h-18z', '#2f6fb0', 6)) +
  (o.mic ? G('translate(26 1430)', P('M-9 0 h18 v40 h-18z', '#1a1210', 6), P('M0 40 q20 200 -30 560', 'none', 7)) : '') +
  G(`translate(0 ${o.bob || 0}) rotate(${o.tilt || 0} 0 1160)`, kemalHead(o));

export const nermin = ({ m = 0, look = [0, 8], blink = false, brow = 0, tilt = 0 } = {}) =>
  P('M-300 1980 q-20 -600 130 -676 q80 -34 170 -34 q90 0 170 34 q150 76 130 676z', '#b5533c', 11) + P('M-92 1262 q92 150 184 0 l-20 -30 h-144z', '#f0dcc0', 9) + P('M0 1368 v620', 'none', 8) + [1450, 1570, 1690].map(y => `<circle cx="26" cy="${y}" r="12" fill="${CREAM}" stroke="${I}" stroke-width="7"/>`).join('') +
  G(`rotate(${tilt} 0 1160)`,
    P('M-226 1010 q-60 -540 226 -540 q286 0 226 540 q-60 60 -120 40 h-212 q-60 20 -120 -40z', '#4a2a20', 12) + P('M-70 1090 h140 v170 q-70 60 -140 0z', '#dca27c', 11) +
    P('M-178 720 q10 -170 178 -170 q168 0 178 170 v130 q-10 230 -178 268 q-168 -38 -178 -268z', '#efb890', 12) + P('M-190 760 q10 -190 120 -214 q60 90 262 126 q0 -190 -192 -206 q-210 10 -190 294z', '#4a2a20', 10) +
    [-1, 1].map(k => eye(k * .92, look, blink, .35)).join('') + G(`translate(0 ${-brow})`, P('M-142 716 q50 -26 108 0', 'none', 14), P('M142 700 q-50 -34 -108 -4', 'none', 14)) +
    `<g fill="#ffffff33" stroke="${I}" stroke-width="9"><rect x="-150" y="838" width="126" height="78" rx="34"/><rect x="24" y="838" width="126" height="78" rx="34"/></g>` + P('M-24 868 q24 -18 48 0', 'none', 9) +
    P('M-4 850 q-26 66 -22 80 q26 20 50 2', 'none', 8) + G('translate(0 -26) scale(.86 1)', mouth(m, 1036)));

export const riza = ({ m = 0, look = [0, 0], blink = false } = {}) => // the doorman, drawn at bust scale and far too wide for it
  P('M-470 1980 q-30 -720 200 -800 q120 -40 270 -40 q150 0 270 40 q230 80 200 800z', '#1f1c22', 13) + P('M-120 1150 L0 1500 L120 1150z', '#f4efe4', 10) + P('M-26 1236 h52 l24 190 l-50 60 l-50 -60z', '#8f1226', 9) + P('M-130 1140 L-210 1200 L-60 1560 L0 1500z M130 1140 L210 1200 L60 1560 L0 1500z', '#2c2831', 10) +
  P('M-150 1010 h300 v160 q-150 90 -300 0z', '#c98a64', 12) + P('M-178 660 q0 -180 178 -180 q178 0 178 180 v210 q0 230 -178 250 q-178 -20 -178 -250z', '#d79a72', 12) +
  P('M-176 700 q-10 -210 176 -222 q186 12 176 222 q-50 -120 -176 -120 q-126 0 -176 120z', '#3a2c26', 9) + [-1, 1].map(k => G(`translate(${k * 4} 152) scale(.82)`, eye(k, look, blink, .8))).join('') + P('M-158 736 q70 -20 144 26 M158 736 q-70 -20 -144 26', 'none', 22) +
  P('M-10 800 q-50 86 -36 108 q46 30 92 0 q14 -22 -36 -108', '#c98a64', 9) + G('translate(0 -26)', mouth(m, 1030)) + P('M-100 1050 q100 70 200 0', 'none', 7, 'opacity=".45"') +
  P('M-190 760 q0 -310 190 -310 q190 0 190 310', 'none', 22) + P('M-216 740 h40 v120 h-40 q-20 -60 0 -120z M216 740 h-40 v120 h40 q20 -60 0 -120z', '#3c3a42', 9) + P('M-196 850 q-10 150 96 172', 'none', 11) + `<circle cx="-92" cy="1022" r="17" fill="#3c3a42" stroke="${I}" stroke-width="8"/>`;

export const emcee = ({ m = 0, sway = 0 } = {}) => G(`rotate(${sway} 0 1900)`,
  P('M-300 1980 q-20 -620 130 -690 q80 -34 170 -34 q90 0 170 34 q150 70 130 690z', '#a31230', 11) + [...Array(150).keys()].map(i => { const y = 1300 + rnd(i) * 640, x = (rnd(i + 500) - .5) * 520; return Math.abs(x) < 60 + (y - 1290) * .2 ? '' : `<circle cx="${x}" cy="${y}" r="9" fill="${rnd(i + 90) > .6 ? '#ff8d94' : '#d4213f'}"/>`; }).join('') +
  P('M-100 1250 L0 1560 L100 1250z', '#fff', 9) + P('M-70 1290 l140 70 v-70 l-140 70z', '#17110f', 7) + P('M-80 1110 h160 v150 q-80 70 -160 0z', '#cf946c', 11) +
  P('M-186 700 q0 -180 186 -180 q186 0 186 180 v170 q0 240 -186 262 q-186 -22 -186 -262z', '#dda27a', 12) + P('M-196 740 q-20 -270 200 -276 q220 0 190 276 q-20 -120 -70 -150 q-150 40 -250 -20 q-50 60 -70 170z', '#17110f', 10) +
  [-1, 1].map(k => P(`M${k * 86 - 50} 806 q50 -46 100 0`, 'none', 12) + P(`M${k * 86 - 50} 720 q50 -40 100 0`, 'none', 14)).join('') + P('M-10 800 q-40 90 -30 110 q40 28 80 0', 'none', 9) + P('M-60 960 q60 -26 120 0', 'none', 12) + G('translate(0 -20)', mouth(m * 1.2, 1024)) +
  limb([[230, 1560], [270, 1300], [96, 1190]], 70, '#a31230') + P('M36 1130 l44 -34 l92 130 l-34 26z', '#3c3a42', 9) + `<circle cx="44" cy="1096" r="46" fill="#c9cdd3" stroke="${I}" stroke-width="10"/>` + P('M66 1160 q50 -40 90 10 q20 50 -30 70 q-50 10 -60 -80z', '#dda27a', 9));

const small = (hair, coat, extra) => P('M-110 420 q-10 -230 60 -260 q50 -18 100 0 q70 30 60 260z', coat, 9) + P('M-66 30 q0 -76 66 -76 q66 0 66 76 v40 q0 80 -66 90 q-66 -10 -66 -90z', SKIN, 9) + P('M-72 50 q-12 -112 72 -112 q84 0 72 112 q-20 -50 -72 -54 q-52 4 -72 54z', hair, 8) + P('M-38 52 q14 -12 28 0 M10 52 q14 -12 28 0', 'none', 8) + P('M-34 98 q34 -22 68 0 q-34 14 -68 0z', hair, 6) + extra;
const hand = (x, y) => `<circle cx="${x}" cy="${y}" r="25" fill="${SKIN}" stroke="${I}" stroke-width="8"/>`;
export const sazci = (beat, bob) => G(`translate(0 ${bob})`, small('#5a5048', '#23314f', G('translate(-10 330) rotate(-16)', P('M20 -14 h330 v26 h-330z', '#9a5a2a', 8), P('M340 -20 h64 v38 h-64z', '#6d3c18', 8), P('M40 0 q-20 -76 -130 -70 q-80 20 -80 70 q0 50 80 70 q110 6 130 -70z', '#c07a37', 9), P('M-120 0 h460', 'none', 4)) + limb([[84, 210], [190, 330], [236 + 26 * Math.sin(beat * .8), 262]], 34, '#23314f') + limb([[-84, 210], [-150, 320], [-70, 330 + 22 * Math.sin(beat * Math.PI * 4)]], 34, '#23314f') + hand(236 + 26 * Math.sin(beat * .8), 262) + hand(-66, 332 + 22 * Math.sin(beat * Math.PI * 4))));
export const darbukaci = (beat, bob) => { const a = Math.abs(Math.sin(beat * Math.PI * 2)), b = Math.abs(Math.sin(beat * Math.PI * 2 + 1.2)); return G(`translate(0 ${bob})`, small('#17110f', '#3f6b45', P('M-64 262 h150 q10 60 -46 90 v60 q40 20 40 60 h-140 q0 -40 40 -60 v-60 q-56 -30 -44 -90z', '#d9b24c', 9) + P('M-70 262 q80 -34 162 0 q-80 34 -162 0z', CREAM, 8) + limb([[-84, 210], [-140, 290], [-34, 250 - 46 * a]], 34, '#3f6b45') + limb([[84, 210], [150, 290], [50, 250 - 46 * b]], 34, '#3f6b45') + hand(-30, 250 - 46 * a) + hand(46, 250 - 46 * b))); };

export const curtain = (light = 1, x0 = 0) => [...Array(19).keys()].map(i => `<path d="M${i * 60 - 30} -20 q14 960 0 1960 h64 v-1960z" fill="${i % 2 ? '#6d0c22' : '#4c0717'}" opacity="${light}"/>`).join('') + P('M-20 -20 h1120 v150 q-70 70 -140 0 q-70 70 -140 0 q-70 70 -140 0 q-70 70 -140 0 q-70 70 -140 0 q-70 70 -140 0 q-70 70 -140 0 q-70 70 -140 0z', '#8d1029', 9);
export const fruit = () => P('M-330 0 q330 130 660 0 q-60 90 -330 96 q-270 -6 -330 -96z', '#e9edf0', 10) + [...Array(9).keys()].map(i => { const c = [['#e8452f', '#c9302a'], ['#ffb347', '#e8791c'], ['#d7ec9c', '#5f9e3c']][i % 3]; return G(`translate(0 40) rotate(${(i - 4) * 20})`, P('M0 -20 L-62 -224 Q0 -262 62 -224z', c[1], 9), P('M0 -44 L-44 -204 Q0 -232 44 -204z', c[0], 0, 'stroke="none"'), i % 3 ? P('M0 -60 V-206 M-6 -70 L-26 -200 M6 -70 L26 -200', 'none', 4, 'opacity=".3"') : P('M-14 -170 v12 M14 -170 v12 M0 -140 v12', 'none', 8)); }).join('') + P('M-300 8 q300 110 600 0 q-40 -46 -300 -40 q-260 -6 -300 40z', '#f3d35c', 9) + P('M0 -330 v170', 'none', 9) + P('M-90 -320 q90 -90 180 0 q-45 -20 -90 0 q-45 -20 -90 0z', '#e3202b', 8);
export const leblebi = (x, y, r = 1, rot = 0) => G(`translate(${x} ${y}) rotate(${rot}) scale(${r})`, P('M-40 6 q-6 -46 34 -46 q14 -10 24 4 q34 10 24 46 q-12 34 -44 32 q-32 -4 -38 -36z', '#e2b04a', r > 1 ? 11 / r : 9), P('M-14 -14 q12 -12 26 -4', 'none', r > 1 ? 8 / r : 6, 'opacity=".6"'));
export const cap = s => s ? `<div class="cap">${s}</div>` : '';

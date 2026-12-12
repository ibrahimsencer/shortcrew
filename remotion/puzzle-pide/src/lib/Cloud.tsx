import React from 'react';
import {interpolate} from 'remotion';
import {PALETTE, PIECES} from '../config';
import {clamp, easeInOut, lerp, prog, sp} from './anim';
import {Piece} from './Puzzle';

export const CLOUD = {rx: 240, ry: 172, pieceS: 96};

// where each piece rests inside the cloud (relative to its centre)
export const SLOTS: {x: number; y: number; rot: number}[] = [
  {x: -112, y: -40, rot: -14},
  {x: 58, y: -62, rot: 12},
  {x: -28, y: 62, rot: 9},
  {x: 118, y: 46, rot: -18},
];

export const cloudPath = (rx: number, ry: number, bumps = 12) => {
  const pts: [number, number][] = [];
  for (let i = 0; i < bumps; i++) {
    const a = (i / bumps) * Math.PI * 2 - Math.PI / 2 + 0.13;
    pts.push([Math.cos(a) * rx, Math.sin(a) * ry]);
  }
  let d = `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
  for (let i = 0; i < bumps; i++) {
    const p = pts[i];
    const q = pts[(i + 1) % bumps];
    const r = Math.hypot(q[0] - p[0], q[1] - p[1]) * 0.62;
    d += ` A ${r.toFixed(1)} ${r.toFixed(1)} 0 0 1 ${q[0].toFixed(1)} ${q[1].toFixed(1)}`;
  }
  return d + ' Z';
};

/** Cloud centre for a head at (hx, hy) (screen coords). */
export const cloudCenter = (hx: number, hy: number): [number, number] => [clamp(hx + 30, 270, 810), hy - 380];

export type CloudProps = {
  hx: number; // head centre (screen)
  hy: number;
  t: number; // scene seconds
  appear?: number; // 0..1
  have: number; // pieces already resting in the cloud (0..4, in PIECES order)
  incoming?: {i: number; at: number}; // a piece that pops out of the head at scene second `at`
  jitter?: number; // 0..1 crowded / restless
  fadePieces?: number; // 0..1 hide pieces (meditation takes over)
};

export const ThoughtCloud: React.FC<CloudProps> = ({hx, hy, t, appear = 1, have, incoming, jitter = 0, fadePieces = 0}) => {
  const [cx, cy] = cloudCenter(hx, hy);
  const a = clamp(appear);
  if (a <= 0) return null;
  const land = incoming ? incoming.at + 0.95 : 99;
  const bump = incoming ? 0.05 * Math.sin(clamp((t - land) / 0.35) * Math.PI) : 0;
  const shake = jitter * 2.2 * Math.sin(t * 23);
  const s = (0.55 + 0.45 * a) * (1 + bump);
  // thought bubbles from head to cloud
  const bubbles = [
    {k: 0.22, r: 10},
    {k: 0.5, r: 14},
    {k: 0.78, r: 19},
  ];
  const bx0 = hx + 34;
  const by0 = hy - 62;
  const bx1 = cx - 40;
  const by1 = cy + CLOUD.ry * 0.95;
  return (
    <g opacity={a}>
      {bubbles.map((b, k) => {
        const show = clamp(a * 3 - k * 0.6);
        return (
          <circle
            key={k}
            cx={lerp(bx0, bx1, b.k)}
            cy={lerp(by0, by1, b.k)}
            r={b.r * show}
            fill="#FFFFFF"
            stroke={PALETTE.ink}
            strokeWidth={4.5}
            strokeDasharray="7 6"
          />
        );
      })}
      <g transform={`translate(${cx + shake} ${cy}) scale(${s})`}>
        <path d={cloudPath(CLOUD.rx, CLOUD.ry)} fill="#FFFFFF" opacity={0.94} />
        <path d={cloudPath(CLOUD.rx, CLOUD.ry)} fill="none" stroke={PALETTE.ink} strokeWidth={6} strokeDasharray="18 13" strokeLinecap="round" />
        <g opacity={1 - fadePieces}>
          {PIECES.map((_, i) => {
            if (i >= have) return null;
            const sl = SLOTS[i];
            const jx = jitter * 5 * Math.sin(t * 19 + i * 2.1);
            const jy = jitter * 4 * Math.cos(t * 17 + i * 1.3);
            const jr = jitter * 5 * Math.sin(t * 13 + i);
            return <Piece key={i} i={i} x={sl.x + jx} y={sl.y + jy} rot={sl.rot + jr} S={CLOUD.pieceS} shadow={false} t={t} />;
          })}
        </g>
      </g>
      {incoming && <FlyingPiece i={incoming.i} at={incoming.at} t={t} hx={hx} hy={hy} cx={cx} cy={cy} s={s} />}
    </g>
  );
};

/** A piece leaving the head and settling into its slot. Drawn in screen coords. */
const FlyingPiece: React.FC<{i: number; at: number; t: number; hx: number; hy: number; cx: number; cy: number; s: number}> = ({
  i,
  at,
  t,
  hx,
  hy,
  cx,
  cy,
  s,
}) => {
  if (t < at) return null;
  const sl = SLOTS[i];
  const tx = cx + sl.x * s;
  const ty = cy + sl.y * s;
  const out = sp(t, at, {damping: 11, stiffness: 160}); // pop from head
  const fly = prog(t, at + 0.2, at + 0.95, easeInOut);
  const settle = sp(t, at + 0.95, {damping: 9, stiffness: 200});
  // start just above the head, arc up into the slot
  const sx = hx;
  const sy = hy - 70;
  const mx = lerp(sx, tx, 0.5) + 90;
  const my = Math.min(sy, ty) - 60;
  const q = fly;
  const x = (1 - q) * (1 - q) * sx + 2 * (1 - q) * q * mx + q * q * tx;
  const y = (1 - q) * (1 - q) * sy + 2 * (1 - q) * q * my + q * q * ty;
  const scale = interpolate(out, [0, 1], [0.2, 1.25]) * lerp(1, 0.8 * s, fly) * (1 + 0.08 * Math.sin(settle * Math.PI));
  const rot = lerp(-25, sl.rot, fly) + 360 * fly;
  const glow = 1 - clamp((t - at - 1.0) / 0.6);
  const sparkle = clamp((t - at) / 1.4);
  return (
    <g>
      {/* little trail of sparkles */}
      {[0.15, 0.3, 0.45].map((k, n) => {
        const qq = clamp(q - k);
        if (qq <= 0 || q >= 1) return null;
        const px = (1 - qq) * (1 - qq) * sx + 2 * (1 - qq) * qq * mx + qq * qq * tx;
        const py = (1 - qq) * (1 - qq) * sy + 2 * (1 - qq) * qq * my + qq * qq * ty;
        return <circle key={n} cx={px} cy={py} r={9 - n * 2.5} fill={PIECES[i].color} opacity={0.7 - n * 0.2} />;
      })}
      <Piece i={i} x={x} y={y} rot={rot} S={CLOUD.pieceS * 1.0} scale={scale} glow={glow} shadow={false} t={t} />
      {sparkle < 1 && t > at + 0.95 && (
        <g opacity={1 - clamp((t - at - 0.95) / 0.5)}>
          {[0, 1, 2, 3, 4, 5].map((n) => {
            const ang = (n / 6) * Math.PI * 2;
            const r = 70 + 40 * clamp((t - at - 0.95) / 0.5);
            return (
              <path
                key={n}
                d={`M ${tx + Math.cos(ang) * r * 0.7} ${ty + Math.sin(ang) * r * 0.7} L ${tx + Math.cos(ang) * r} ${ty + Math.sin(ang) * r}`}
                stroke={PIECES[i].color}
                strokeWidth={6}
                strokeLinecap="round"
              />
            );
          })}
        </g>
      )}
    </g>
  );
};

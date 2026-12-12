import React from 'react';
import {PALETTE, PIECES} from '../config';
import {Icon} from './Icons';
import {PideArt} from './PideArt';

// Classic jigsaw knob (edge from x=0 to x=1, y = outward). Symmetric, so neighbours match exactly.
const KNOB: number[][] = [
  [0.35, 0],
  [0.41, 0, 0.45, 0.05, 0.415, 0.105],
  [0.355, 0.185, 0.385, 0.285, 0.5, 0.285],
  [0.615, 0.285, 0.645, 0.185, 0.585, 0.105],
  [0.55, 0.05, 0.59, 0, 0.65, 0],
  [1, 0],
];

const edge = (ax: number, ay: number, bx: number, by: number, sign: number) => {
  if (sign === 0) return `L ${bx} ${by}`;
  const dx = bx - ax;
  const dy = by - ay;
  const L = Math.hypot(dx, dy);
  const ux = dx / L;
  const uy = dy / L;
  const nx = uy; // outward normal for a clockwise outline (y down)
  const ny = -ux;
  const m = (u: number, v: number) =>
    `${(ax + ux * u * L + nx * v * L * sign).toFixed(2)} ${(ay + uy * u * L + ny * v * L * sign).toFixed(2)}`;
  return KNOB.map((s) =>
    s.length === 2 ? `L ${m(s[0], s[1])}` : `C ${m(s[0], s[1])} ${m(s[2], s[3])} ${m(s[4], s[5])}`,
  ).join(' ');
};

// internal edges of the 2x2: +1 = tab sticks out of the first piece
const V = [1, -1]; // right edge of column 0, per row
const H = [-1, 1]; // bottom edge of row 0, per column

export const sides = (r: number, c: number) => ({
  top: r === 0 ? 0 : -H[c],
  right: c === 1 ? 0 : V[r],
  bottom: r === 1 ? 0 : H[c],
  left: c === 0 ? 0 : -V[r],
});

export const piecePath = (r: number, c: number, S: number) => {
  const sd = sides(r, c);
  return [
    'M 0 0',
    edge(0, 0, S, 0, sd.top),
    edge(S, 0, S, S, sd.right),
    edge(S, S, 0, S, sd.bottom),
    edge(0, S, 0, 0, sd.left),
    'Z',
  ].join(' ');
};

/** Center of piece i when the 2x2 is assembled around (cx, cy) with piece size S. */
export const assembledPos = (i: number, cx: number, cy: number, S: number): [number, number] => {
  const p = PIECES[i];
  return [cx + (p.col - 0.5) * S, cy + (p.row - 0.5) * S];
};

export type PieceProps = {
  i: number;
  x: number;
  y: number;
  S?: number; // base piece size (square part)
  rot?: number;
  scale?: number;
  opacity?: number;
  reveal?: number; // 0 = colour + icon, 1 = picture (pide) slice
  glow?: number; // 0..1 golden glow
  iconT?: number; // icon animation time (sand etc.)
  shadow?: boolean;
  t?: number; // seconds, for steam in the picture
};

export const Piece: React.FC<PieceProps> = ({
  i,
  x,
  y,
  S = 100,
  rot = 0,
  scale = 1,
  opacity = 1,
  reveal = 0,
  glow = 0,
  iconT = 0.5,
  shadow = true,
  t = 0,
}) => {
  const p = PIECES[i];
  const d = piecePath(p.row, p.col, S);
  const id = `pc${i}-${Math.round(S)}`;
  if (opacity <= 0.001 || scale <= 0.001) return null;
  return (
    <g transform={`translate(${x.toFixed(2)} ${y.toFixed(2)}) rotate(${rot.toFixed(2)}) scale(${scale.toFixed(4)})`} opacity={opacity}>
      <g transform={`translate(${-S / 2} ${-S / 2})`}>
        <defs>
          <clipPath id={id}>
            <path d={d} />
          </clipPath>
        </defs>
        {glow > 0 && (
          <path d={d} fill="none" stroke={PALETTE.gold} strokeWidth={S * 0.16} strokeLinejoin="round" opacity={glow * 0.75} filter="url(#softBlur)" />
        )}
        {shadow && <path d={d} fill="rgba(40,25,10,0.16)" transform={`translate(${S * 0.04} ${S * 0.06})`} />}
        <path d={d} fill={p.color} />
        <g clipPath={`url(#${id})`}>
          {/* soft inner light along the top-left, darker bottom-right: a sticker-like volume */}
          <path d={d} fill="none" stroke={p.light} strokeWidth={S * 0.09} opacity={0.55 * (1 - reveal)} transform={`translate(${S * 0.025} ${S * 0.025})`} />
          {reveal > 0 && (
            <g opacity={reveal} transform={`translate(${-p.col * S} ${-p.row * S})`}>
              <PideArt size={S * 2} t={t} />
            </g>
          )}
          <path d={d} fill="none" stroke={p.color} strokeWidth={S * 0.08} opacity={reveal * 0.9} />
        </g>
        {reveal < 1 && (
          <g opacity={1 - reveal} transform={`translate(${S / 2} ${S / 2}) scale(${(S / 100) * 0.62})`}>
            <Icon kind={p.icon} t={iconT} />
          </g>
        )}
        <path d={d} fill="none" stroke={PALETTE.ink} strokeWidth={Math.max(3, S * 0.035)} strokeLinejoin="round" />
      </g>
    </g>
  );
};

/** Small flat piece used as a caption marker (HTML svg). */
export const PieceBadge: React.FC<{i: number; size: number}> = ({i, size}) => {
  const p = PIECES[i];
  const S = 100;
  return (
    <svg width={size} height={size} viewBox="-20 -20 140 140" style={{flex: 'none'}}>
      <path d={piecePath(p.row, p.col, S)} fill={p.color} stroke={PALETTE.ink} strokeWidth={7} strokeLinejoin="round" />
      <g transform={`translate(50 50) scale(0.6)`}>
        <Icon kind={p.icon} t={0.5} />
      </g>
    </svg>
  );
};

import React from 'react';
import {IconKind, PALETTE, PIECES, Sides} from '../config';
import {Icon} from './Icons';
import {Pizza} from './Pizza';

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
  const m = (u: number, v: number) => `${(ax + ux * u * L + nx * v * L * sign).toFixed(2)} ${(ay + uy * u * L + ny * v * L * sign).toFixed(2)}`;
  return KNOB.map((s) => (s.length === 2 ? `L ${m(s[0], s[1])}` : `C ${m(s[0], s[1])} ${m(s[2], s[3])} ${m(s[4], s[5])}`)).join(' ');
};

// 2x2 internal edges: +1 = tab sticks out of the first piece
const V = [1, -1];
const H = [-1, 1];
const gridSides = (r: number, c: number): Sides => ({
  top: r === 0 ? 0 : -H[c],
  right: c === 1 ? 0 : V[r],
  bottom: r === 1 ? 0 : H[c],
  left: c === 0 ? 0 : -V[r],
});
export const sidesOf = (id: IconKind): Sides => {
  const p = PIECES[id];
  return p.grid ? gridSides(p.grid[0], p.grid[1]) : p.sides!;
};

export const piecePath = (sd: Sides, S: number) =>
  ['M 0 0', edge(0, 0, S, 0, sd.top), edge(S, 0, S, S, sd.right), edge(S, S, 0, S, sd.bottom), edge(0, S, 0, 0, sd.left), 'Z'].join(' ');

/** centre of a needed piece when the 2x2 is assembled around (cx, cy) */
export const assembledPos = (id: IconKind, cx: number, cy: number, S: number): [number, number] => {
  const g = PIECES[id].grid!;
  return [cx + (g[1] - 0.5) * S, cy + (g[0] - 0.5) * S];
};

export type PieceProps = {
  id: IconKind;
  x: number;
  y: number;
  S?: number;
  rot?: number;
  scale?: number;
  opacity?: number;
  reveal?: number; // 0 icon, 1 pizza picture
  glow?: number;
  seam?: number; // 1 = outline, 0 = no outline (picture becomes one image)
  dim?: number; // 0..1 grey-out
  t?: number;
};

export const Piece: React.FC<PieceProps> = ({id, x, y, S = 100, rot = 0, scale = 1, opacity = 1, reveal = 0, glow = 0, seam = 1, dim = 0, t = 0}) => {
  if (opacity <= 0.001 || scale <= 0.001) return null;
  const p = PIECES[id];
  const d = piecePath(sidesOf(id), S);
  const cid = `pc-${id}-${Math.round(S)}`;
  const g = p.grid ?? [0, 0];
  return (
    <g transform={`translate(${x.toFixed(2)} ${y.toFixed(2)}) rotate(${rot.toFixed(2)}) scale(${scale.toFixed(4)})`} opacity={opacity}>
      <g transform={`translate(${-S / 2} ${-S / 2})`}>
        <defs>
          <clipPath id={cid}>
            <path d={d} />
          </clipPath>
        </defs>
        {glow > 0 && <path d={d} fill="none" stroke={PALETTE.gold} strokeWidth={S * 0.2} strokeLinejoin="round" opacity={glow * 0.85} filter="url(#softBlur)" />}
        {seam > 0.5 && <path d={d} fill="rgba(20,10,40,0.22)" transform={`translate(${S * 0.04} ${S * 0.06})`} />}
        <path d={d} fill={p.color} />
        <g clipPath={`url(#${cid})`}>
          <path d={d} fill="none" stroke="#fff" strokeWidth={S * 0.08} opacity={0.35 * (1 - reveal)} transform={`translate(${S * 0.03} ${S * 0.03})`} />
          {reveal > 0 && (
            <g opacity={reveal}>
              <rect x={-S} y={-S} width={S * 4} height={S * 4} fill="url(#gingham)" />
              <g transform={`translate(${S * (1 - g[1])} ${S * (1 - g[0])})`}>
                <Pizza r={S * 0.86} stage={{}} id={`pz-${id}`} />
              </g>
            </g>
          )}
        </g>
        {reveal < 1 && (
          <g opacity={1 - reveal} transform={`translate(${S / 2} ${S / 2}) scale(${(S / 100) * 0.6})`}>
            <Icon kind={id} />
          </g>
        )}
        {dim > 0 && <path d={d} fill="#2A2D4A" opacity={dim * 0.55} />}
        <path d={d} fill="none" stroke={PALETTE.ink} strokeWidth={Math.max(3, S * 0.035)} strokeLinejoin="round" opacity={seam} />
      </g>
    </g>
  );
};

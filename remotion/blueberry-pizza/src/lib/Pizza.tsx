import React from 'react';
import {PALETTE} from '../config';
import {clamp} from './anim';

const ink = PALETTE.ink;

// Fixed blueberry layout (unit circle coords), honey drizzle path.
export const BERRIES: [number, number][] = [
  [-0.42, -0.38], [0.1, -0.55], [0.5, -0.28], [-0.12, -0.12], [0.3, 0.08], [-0.55, 0.08], [0.6, 0.32],
  [-0.3, 0.38], [0.08, 0.5], [0.34, -0.62], [-0.08, 0.2], [-0.62, -0.18], [0.42, 0.52], [-0.4, -0.02], [0.18, -0.25],
];
const DRIZZLE = 'M -0.62 -0.4 L -0.2 -0.66 L -0.48 -0.05 L 0.1 -0.6 L -0.32 0.3 L 0.5 -0.45 L 0.05 0.55 L 0.62 0.05 L 0.38 0.5';

export type PizzaStage = {
  dough?: number; // 0..1 rolled size
  cheese?: number; // 0..1
  berries?: number; // 0..1 (count fraction)
  honey?: number; // 0..1 drizzle drawn
  baked?: number; // 0..1
  bite?: number; // 0..1 one bite out of the right edge
};

/** Top-down pizza in a circle of radius r around 0,0 (with slight squash for perspective if persp<1). */
export const Pizza: React.FC<{r: number; stage: PizzaStage; persp?: number; id: string; seed?: number}> = ({r, stage, persp = 1, id}) => {
  const d = clamp(stage.dough ?? 1);
  const ch = clamp(stage.cheese ?? 1);
  const be = clamp(stage.berries ?? 1);
  const ho = clamp(stage.honey ?? 1);
  const bk = clamp(stage.baked ?? 1);
  const bite = clamp(stage.bite ?? 0);
  if (d <= 0) return null;
  const R = r * (0.45 + 0.55 * d);
  const crust = bk > 0 ? mixHex(PALETTE.dough, '#D9893B', bk) : PALETTE.dough;
  const n = Math.round(BERRIES.length * be);
  return (
    <g transform={`scale(1 ${persp})`}>
      <defs>
        <mask id={`${id}-bite`}>
          <rect x={-r * 2} y={-r * 2} width={r * 4} height={r * 4} fill="#fff" />
          {bite > 0 &&
            [-0.2, 0, 0.2].map((k, i) => <circle key={i} cx={R * (1.02 - 0.0 * bite)} cy={R * k} r={R * 0.2 * bite + 0.01} fill="#000" />)}
        </mask>
      </defs>
      <g mask={`url(#${id}-bite)`}>
        <circle cx={6} cy={10} r={R} fill="rgba(0,0,0,0.15)" />
        <circle cx={0} cy={0} r={R} fill={crust} stroke={ink} strokeWidth={6} />
        {ch > 0 && (
          <g opacity={ch}>
            <path
              d={blob(R * 0.8 * (0.6 + 0.4 * ch))}
              fill={bk > 0.5 ? '#FFE7A8' : PALETTE.cheese}
              stroke={mixHex('#F3D9A0', '#E2A04A', bk)}
              strokeWidth={4}
            />
            {bk > 0 &&
              [[-0.3, 0.1], [0.2, -0.35], [0.35, 0.3], [-0.15, -0.5]].map(([x, y], k) => (
                <ellipse key={k} cx={x * R} cy={y * R} rx={R * 0.09} ry={R * 0.06} fill="#E9A752" opacity={bk * 0.7} />
              ))}
          </g>
        )}
        {BERRIES.slice(0, n).map(([x, y], k) => (
          <g key={k}>
            <circle cx={x * R} cy={y * R} r={R * 0.1} fill={bk > 0.5 ? '#35308F' : PALETTE.berry} stroke={ink} strokeWidth={3} />
            <circle cx={x * R - R * 0.03} cy={y * R - R * 0.035} r={R * 0.025} fill="#B9B6FF" />
            {bk > 0.5 && <ellipse cx={x * R + R * 0.06} cy={y * R + R * 0.08} rx={R * 0.07} ry={R * 0.04} fill="#7B4DFF" opacity={0.45} />}
          </g>
        ))}
        {ho > 0 && (
          <path
            d={DRIZZLE}
            transform={`scale(${R})`}
            fill="none"
            stroke={PALETTE.honey}
            strokeWidth={0.05}
            strokeLinecap="round"
            strokeLinejoin="round"
            pathLength={1}
            strokeDasharray={`${ho} 1`}
            opacity={0.95}
          />
        )}
        <circle cx={0} cy={0} r={R * 0.92} fill="none" stroke={mixHex('#F3D9A0', '#B8692A', bk)} strokeWidth={3} opacity={0.6} />
      </g>
      {bite > 0.3 &&
        [[1.0, -0.36], [1.12, 0.02], [0.96, 0.36]].map(([x, y], k) => (
          <circle key={k} cx={x * R + 20 * bite} cy={y * R + 26 * bite} r={5} fill={PALETTE.crust} stroke={ink} strokeWidth={2} opacity={1 - bite * 0.4} />
        ))}
    </g>
  );
};

/** A slice (tip at 0,0 pointing left; crust on the right). len = tip→crust. */
export const Slice: React.FC<{len: number; bite?: number; id: string}> = ({len, bite = 0, id}) => {
  const L = len;
  const w = L * 0.5;
  return (
    <g>
      <defs>
        <mask id={`${id}-m`}>
          <rect x={-L} y={-L} width={L * 3} height={L * 3} fill="#fff" />
          {bite > 0 && (
            <g>
              <circle cx={L * 0.05} cy={-L * 0.06} r={L * 0.16 * bite} fill="#000" />
              <circle cx={L * 0.12} cy={L * 0.12} r={L * 0.14 * bite} fill="#000" />
              <circle cx={-L * 0.02} cy={L * 0.06} r={L * 0.13 * bite} fill="#000" />
            </g>
          )}
        </mask>
      </defs>
      <g mask={`url(#${id}-m)`}>
        <path d={`M 0 0 L ${L} ${-w / 2} Q ${L * 1.06} 0 ${L} ${w / 2} Z`} fill="#FFE7A8" stroke={ink} strokeWidth={6} strokeLinejoin="round" />
        <path d={`M ${L * 0.9} ${-w / 2 + 3} Q ${L * 1.12} 0 ${L * 0.9} ${w / 2 - 3}`} stroke="#D9893B" strokeWidth={L * 0.11} fill="none" strokeLinecap="round" />
        {[[0.35, 0.02], [0.55, -0.1], [0.6, 0.12], [0.78, -0.02], [0.45, 0.13], [0.72, -0.17]].map(([x, y], k) => (
          <g key={k}>
            <circle cx={x * L} cy={y * L} r={L * 0.06} fill="#35308F" stroke={ink} strokeWidth={2.5} />
            <circle cx={x * L - 3} cy={y * L - 3} r={2.4} fill="#B9B6FF" />
          </g>
        ))}
        <path d={`M ${L * 0.25} 0 L ${L * 0.5} ${-L * 0.14} L ${L * 0.62} ${L * 0.06} L ${L * 0.82} ${-L * 0.1}`} stroke={PALETTE.honey} strokeWidth={6} fill="none" strokeLinecap="round" />
      </g>
    </g>
  );
};

const blob = (r: number) => {
  const pts: string[] = [];
  for (let k = 0; k <= 16; k++) {
    const a = (k / 16) * Math.PI * 2;
    const rr = r * (1 + 0.05 * Math.sin(a * 5) + 0.03 * Math.cos(a * 3));
    pts.push(`${(Math.cos(a) * rr).toFixed(1)} ${(Math.sin(a) * rr).toFixed(1)}`);
  }
  return 'M ' + pts.join(' L ') + ' Z';
};

export const mixHex = (a: string, b: string, t: number) => {
  const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
  const pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  return '#' + pa.map((v, i) => Math.round(v + (pb[i] - v) * clamp(t)).toString(16).padStart(2, '0')).join('');
};

/** Steam wisps above (0,0). */
export const Steam: React.FC<{t: number; w?: number; o?: number}> = ({t, w = 120, o = 1}) => (
  <g opacity={o} fill="none" stroke="#fff" strokeWidth={9} strokeLinecap="round">
    {[-1, 0, 1].map((k) => {
      const ph = (t * 0.9 + k * 0.33) % 1;
      const x = k * w * 0.35;
      const y = -ph * 120;
      return (
        <path
          key={k}
          d={`M ${x} ${y} q 18 -24 0 -48 q -18 -24 0 -48`}
          opacity={Math.sin(ph * Math.PI) * 0.8}
          stroke="#FFFFFF"
        />
      );
    })}
  </g>
);

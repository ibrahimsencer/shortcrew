import React from 'react';
import {AbsoluteFill} from 'remotion';
import {HEIGHT, PALETTE, WIDTH} from '../config';

const ink = PALETTE.ink;

/** Full-frame SVG with shared filters. */
export const Canvas: React.FC<{children: React.ReactNode; bg?: string}> = ({children, bg}) => (
  <AbsoluteFill style={{background: bg ?? PALETTE.paper}}>
    <svg width={WIDTH} height={HEIGHT} viewBox={`0 0 ${WIDTH} ${HEIGHT}`}>
      <defs>
        <filter id="softBlur" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="9" />
        </filter>
        <filter id="bigBlur" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="30" />
        </filter>
      </defs>
      {children}
    </svg>
  </AbsoluteFill>
);

export const Floor: React.FC<{y?: number; color?: string; planks?: boolean}> = ({y = 1500, color = PALETTE.floor, planks = true}) => (
  <g>
    <rect x={0} y={y} width={WIDTH} height={HEIGHT - y} fill={color} />
    {planks &&
      [0, 1, 2, 3].map((k) => (
        <path key={k} d={`M 0 ${y + 70 + k * 95} L ${WIDTH} ${y + 70 + k * 95}`} stroke="rgba(0,0,0,0.06)" strokeWidth={4} />
      ))}
    <path d={`M 0 ${y} L ${WIDTH} ${y}`} stroke={ink} strokeWidth={6} />
  </g>
);

/** Window with a sky gradient; children are clipped to the glass (sun, moon, stars). */
export const Window: React.FC<{
  x: number;
  y: number;
  w: number;
  h: number;
  top: string;
  bottom: string;
  id: string;
  children?: React.ReactNode;
}> = ({x, y, w, h, top, bottom, id, children}) => (
  <g>
    <defs>
      <linearGradient id={`${id}-sky`} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor={top} />
        <stop offset="100%" stopColor={bottom} />
      </linearGradient>
      <clipPath id={`${id}-clip`}>
        <rect x={x} y={y} width={w} height={h} rx={10} />
      </clipPath>
    </defs>
    <rect x={x - 16} y={y - 16} width={w + 32} height={h + 32} rx={16} fill="#FFFFFF" stroke={ink} strokeWidth={6} />
    <rect x={x} y={y} width={w} height={h} rx={10} fill={`url(#${id}-sky)`} />
    <g clipPath={`url(#${id}-clip)`}>{children}</g>
    <rect x={x} y={y} width={w} height={h} rx={10} fill="none" stroke={ink} strokeWidth={5} />
    <path d={`M ${x + w / 2} ${y} L ${x + w / 2} ${y + h} M ${x} ${y + h / 2} L ${x + w} ${y + h / 2}`} stroke="#FFFFFF" strokeWidth={14} />
    <path d={`M ${x + w / 2} ${y} L ${x + w / 2} ${y + h} M ${x} ${y + h / 2} L ${x + w} ${y + h / 2}`} stroke={ink} strokeWidth={4} opacity={0.5} />
    <rect x={x - 30} y={y + h + 14} width={w + 60} height={20} rx={6} fill="#FFFFFF" stroke={ink} strokeWidth={5} />
  </g>
);

// ── Kitchen (scenes 2 and 7). People stand BEHIND the counter. ─────────────────
export const KITCHEN = {counterTop: 1180, ovenX: 800, ovenY: 740, ovenW: 240, ovenH: 280};

export const KitchenBack: React.FC<{sun?: number; oven?: boolean; ovenOpen?: number; ovenGlow?: number; children?: React.ReactNode}> = ({
  sun = 0.6,
  oven = true,
  ovenOpen = 0,
  ovenGlow = 0,
  children,
}) => {
  const {ovenX: ox, ovenY: oy, ovenW: ow, ovenH: oh} = KITCHEN;
  return (
    <g>
      <rect x={0} y={0} width={WIDTH} height={HEIGHT} fill="#FBF1E1" />
      {/* backsplash tiles */}
      <rect x={0} y={960} width={WIDTH} height={240} fill="#F3E6D1" />
      {Array.from({length: 19}).map((_, k) => (
        <path key={k} d={`M ${k * 60} 960 L ${k * 60} 1200`} stroke="#E2D1B6" strokeWidth={3} />
      ))}
      {[1020, 1080, 1140].map((y) => (
        <path key={y} d={`M 0 ${y} L ${WIDTH} ${y}`} stroke="#E2D1B6" strokeWidth={3} />
      ))}
      <path d={`M 0 960 L ${WIDTH} 960`} stroke={ink} strokeWidth={4} opacity={0.35} />
      <Window x={70} y={560} w={300} h={320} top="#9FD3F7" bottom="#FFE6B5" id="kwin">
        <circle cx={300} cy={640} r={46} fill="#FFD25E" opacity={0.95} />
      </Window>
      {/* warm sunbeam onto the left of the counter: the "warm corner" */}
      <path d="M 90 905 L 370 905 L 610 1180 L 400 1180 Z" fill="#FFD77A" opacity={0.3 * sun} />
      <Floor y={1500} />
      {/* wall oven */}
      {oven && (
      <>
      <rect x={ox - 14} y={oy - 14} width={ow + 28} height={oh + 28} rx={18} fill="#D8D2C8" stroke={ink} strokeWidth={6} />
      <rect x={ox} y={oy} width={ow} height={46} rx={8} fill="#BDB5A8" stroke={ink} strokeWidth={4} />
      {[0, 1, 2].map((k) => (
        <circle key={k} cx={ox + 50 + k * 75} cy={oy + 23} r={11} fill="#FFFFFF" stroke={ink} strokeWidth={4} />
      ))}
      {/* oven cavity */}
      <rect x={ox + 14} y={oy + 62} width={ow - 28} height={oh - 76} rx={10} fill="#3A2A22" />
      <rect x={ox + 14} y={oy + 62} width={ow - 28} height={oh - 76} rx={10} fill="#FF8A2A" opacity={0.25 + 0.6 * ovenGlow} filter="url(#softBlur)" />
      {children}
      {/* door hinged at the bottom: folds down toward us */}
      <g transform={`translate(0 ${oy + oh - 8}) scale(1 ${1 - 1.75 * ovenOpen}) translate(0 ${-(oy + oh - 8)})`}>
        <rect x={ox + 8} y={oy + 56} width={ow - 16} height={oh - 64} rx={12} fill="#CFC7BA" stroke={ink} strokeWidth={5} />
        <rect x={ox + 34} y={oy + 96} width={ow - 68} height={oh - 150} rx={8} fill="#4A3426" stroke={ink} strokeWidth={4} />
        <rect x={ox + 34} y={oy + 96} width={ow - 68} height={oh - 150} rx={8} fill="#FF9A3C" opacity={0.2 + 0.55 * ovenGlow} />
        <rect x={ox + 40} y={oy + 70} width={ow - 80} height={12} rx={6} fill="#8C8478" stroke={ink} strokeWidth={3} />
      </g>
      </>
      )}
    </g>
  );
};

/** Counter from x0 to the right wall. People behind it lose their legs; someone left of x0 stands beside it. */
export const KitchenFront: React.FC<{x0?: number}> = ({x0 = 400}) => {
  const top = KITCHEN.counterTop;
  const n = 3;
  const w = (WIDTH - x0 - 20) / n;
  return (
    <g>
      <rect x={x0} y={top} width={WIDTH - x0 + 20} height={30} rx={8} fill={PALETTE.wood} stroke={ink} strokeWidth={6} />
      <rect x={x0 + 20} y={top + 30} width={WIDTH - x0} height={1500 - top - 30} fill="#F2E3CC" stroke={ink} strokeWidth={6} />
      {Array.from({length: n}).map((_, k) => {
        const x = x0 + 20 + k * w;
        return (
          <g key={k}>
            <rect x={x + 16} y={top + 52} width={w - 32} height={1500 - top - 82} rx={10} fill="none" stroke={ink} strokeWidth={4} opacity={0.55} />
            <circle cx={k % 2 ? x + 34 : x + w - 34} cy={top + 150} r={8} fill={ink} opacity={0.7} />
          </g>
        );
      })}
    </g>
  );
};

/** Bowl (front view) with optional rising dough. */
export const Bowl: React.FC<{x: number; y: number; rise?: number; s?: number}> = ({x, y, rise = 0, s = 1}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path
      d={`M -58 -40 C -56 ${-60 - rise * 70} 56 ${-60 - rise * 70} 58 -40 Z`}
      fill={PALETTE.dough}
      stroke={ink}
      strokeWidth={5}
      strokeLinejoin="round"
    />
    {rise > 0.3 && (
      <g opacity={(rise - 0.3) / 0.7} stroke="#E6CFA8" strokeWidth={4} fill="none" strokeLinecap="round">
        <path d={`M -22 ${-52 - rise * 40} q 8 -6 16 0`} />
        <path d={`M 10 ${-56 - rise * 46} q 8 -6 16 0`} />
      </g>
    )}
    <path d="M -70 -42 L 70 -42 C 66 -6 40 4 0 4 C -40 4 -66 -6 -70 -42 Z" fill="#7FB7E8" stroke={ink} strokeWidth={6} strokeLinejoin="round" />
    <path d="M -50 -30 C -46 -16 -30 -8 -12 -6" stroke="#FFFFFF" strokeWidth={6} fill="none" strokeLinecap="round" opacity={0.6} />
  </g>
);

export const Heart: React.FC<{x: number; y: number; s?: number; o?: number}> = ({x, y, s = 1, o = 1}) => (
  <path
    d="M 0 10 C -24 -8 -14 -30 0 -18 C 14 -30 24 -8 0 10 Z"
    transform={`translate(${x} ${y}) scale(${s})`}
    fill="#FF6B6B"
    stroke={ink}
    strokeWidth={3.5}
    opacity={o}
  />
);

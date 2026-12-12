import React from 'react';
import {AbsoluteFill} from 'remotion';
import {HEIGHT, PALETTE, WIDTH} from '../config';

const ink = PALETTE.ink;

/** Full-frame SVG with shared filters and patterns. */
export const Canvas: React.FC<{children: React.ReactNode; bg?: string; filter?: string}> = ({children, bg, filter}) => (
  <AbsoluteFill style={{background: bg ?? PALETTE.paper, filter}}>
    <svg width={WIDTH} height={HEIGHT} viewBox={`0 0 ${WIDTH} ${HEIGHT}`}>
      <defs>
        <filter id="softBlur" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="9" />
        </filter>
        <filter id="bigBlur" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="30" />
        </filter>
        <pattern id="gingham" width="56" height="56" patternUnits="userSpaceOnUse">
          <rect width="56" height="56" fill="#FFF8EC" />
          <rect width="28" height="56" fill="#F26B6B" opacity="0.35" />
          <rect width="56" height="28" fill="#F26B6B" opacity="0.35" />
        </pattern>
        <radialGradient id="lampGlow" cx="0.5" cy="0" r="1">
          <stop offset="0%" stopColor="#FFE9A8" stopOpacity="0.9" />
          <stop offset="60%" stopColor="#FFD36B" stopOpacity="0.25" />
          <stop offset="100%" stopColor="#FFD36B" stopOpacity="0" />
        </radialGradient>
      </defs>
      {children}
    </svg>
  </AbsoluteFill>
);

export const Floor: React.FC<{y: number; color: string; line?: string}> = ({y, color, line = ink}) => (
  <g>
    <rect x={-200} y={y} width={WIDTH + 400} height={HEIGHT - y + 10} fill={color} />
    {[0, 1, 2, 3].map((k) => (
      <path key={k} d={`M -200 ${y + 70 + k * 95} L ${WIDTH + 200} ${y + 70 + k * 95}`} stroke="rgba(0,0,0,0.07)" strokeWidth={4} />
    ))}
    <path d={`M -200 ${y} L ${WIDTH + 200} ${y}`} stroke={line} strokeWidth={6} />
  </g>
);

/** Window with a sky; children clipped to the glass. */
export const Window: React.FC<{x: number; y: number; w: number; h: number; top: string; bottom: string; id: string; children?: React.ReactNode; frame?: string}> = ({
  x,
  y,
  w,
  h,
  top,
  bottom,
  id,
  children,
  frame = '#FFFFFF',
}) => (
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
    <rect x={x - 16} y={y - 16} width={w + 32} height={h + 32} rx={16} fill={frame} stroke={ink} strokeWidth={6} />
    <rect x={x} y={y} width={w} height={h} rx={10} fill={`url(#${id}-sky)`} />
    <g clipPath={`url(#${id}-clip)`}>{children}</g>
    <path d={`M ${x + w / 2} ${y} L ${x + w / 2} ${y + h} M ${x} ${y + h / 2} L ${x + w} ${y + h / 2}`} stroke={frame} strokeWidth={12} />
    <rect x={x} y={y} width={w} height={h} rx={10} fill="none" stroke={ink} strokeWidth={5} />
  </g>
);

/** Table seen from the front: top edge at y. */
export const Table: React.FC<{x: number; w: number; y: number; color?: string; cloth?: boolean; long?: boolean}> = ({x, w, y, color = PALETTE.wood, cloth, long}) => (
  <g>
    <rect x={x + 30} y={y + 40} width={26} height={HEIGHT - y} fill={PALETTE.woodDark} stroke={ink} strokeWidth={5} />
    <rect x={x + w - 56} y={y + 40} width={26} height={HEIGHT - y} fill={PALETTE.woodDark} stroke={ink} strokeWidth={5} />
    {cloth && long ? (
      <g>
        <rect x={x} y={y} width={w} height={1600} fill="url(#gingham)" stroke={ink} strokeWidth={6} />
        <rect x={x} y={y + 150} width={w} height={1450} fill="#000" opacity={0.08} />
        <path d={`M ${x} ${y + 150} L ${x + w} ${y + 150}`} stroke={ink} strokeWidth={4} opacity={0.5} />
      </g>
    ) : cloth ? (
      <path d={`M ${x} ${y} L ${x + w} ${y} L ${x + w + 10} ${y + 170} Q ${x + w / 2} ${y + 200} ${x - 10} ${y + 170} Z`} fill="url(#gingham)" stroke={ink} strokeWidth={6} strokeLinejoin="round" />
    ) : (
      <rect x={x} y={y} width={w} height={48} rx={10} fill={color} stroke={ink} strokeWidth={6} />
    )}
  </g>
);

/** Pendant lamp with a soft cone of light. */
export const Lamp: React.FC<{x: number; y: number; on?: number; cone?: number}> = ({x, y, on = 1, cone = 900}) => (
  <g>
    <path d={`M ${x} -2000 L ${x} ${y - 40}`} stroke={ink} strokeWidth={5} />
    <path d={`M ${x - 230 * 1.4} ${y + cone} L ${x - 40} ${y} L ${x + 40} ${y} L ${x + 230 * 1.4} ${y + cone} Z`} fill="url(#lampGlow)" opacity={0.75 * on} />
    <path d={`M ${x - 70} ${y} Q ${x} ${y - 90} ${x + 70} ${y} Z`} fill="#FF8A3D" stroke={ink} strokeWidth={6} strokeLinejoin="round" />
    <ellipse cx={x} cy={y + 4} rx={24} ry={12} fill={on > 0.5 ? '#FFF3B8' : '#ccc'} stroke={ink} strokeWidth={4} />
  </g>
);

/** Little sparkle star (4-point). */
export const Sparkle: React.FC<{x: number; y: number; r: number; o?: number; color?: string}> = ({x, y, r, o = 1, color = PALETTE.gold}) =>
  r <= 0 ? null : (
    <path
      d={`M ${x} ${y - r} Q ${x + r * 0.18} ${y - r * 0.18} ${x + r} ${y} Q ${x + r * 0.18} ${y + r * 0.18} ${x} ${y + r} Q ${x - r * 0.18} ${y + r * 0.18} ${x - r} ${y} Q ${x - r * 0.18} ${y - r * 0.18} ${x} ${y - r} Z`}
      fill={color}
      stroke={ink}
      strokeWidth={3}
      opacity={o}
    />
  );

const CONF_COLORS = ['#FFC21A', '#FF8A1F', '#8E4DFF', '#2F8CFF', '#FF6FB5', '#3DBE5B', '#E8433A'];
/** Confetti burst from (x,y) started at `at`. */
export const Confetti: React.FC<{t: number; at: number; x: number; y: number; n?: number; spread?: number}> = ({t, at, x, y, n = 46, spread = 900}) => {
  const u = t - at;
  if (u < 0 || u > 3.2) return null;
  return (
    <g>
      {Array.from({length: n}).map((_, k) => {
        const a = -Math.PI / 2 + ((k * 2.399) % 1 - 0.5) * 2.6 + Math.sin(k * 7.1) * 0.3;
        const v = spread * (0.55 + ((k * 0.618) % 1) * 0.6);
        const px = x + Math.cos(a) * v * u * 0.9;
        const py = y + Math.sin(a) * v * u + 900 * u * u;
        const r = (k * 47 + u * 600) % 360;
        return (
          <rect key={k} x={px - 9} y={py - 5} width={18} height={10} rx={2} fill={CONF_COLORS[k % CONF_COLORS.length]} stroke={ink} strokeWidth={1.5} transform={`rotate(${r} ${px} ${py})`} opacity={1 - Math.max(0, u - 2.4) / 0.8} />
        );
      })}
    </g>
  );
};

import React from 'react';
import {IconKind, PALETTE} from '../config';

const ink = PALETTE.ink;

// All icons are drawn in a 100x100 box centred on (0, 0).
export const DoughIcon: React.FC<{rise?: number}> = ({rise = 0}) => (
  <g>
    <path
      d={`M -40 22 C -46 ${-2 - rise * 10} -22 ${-28 - rise * 14} 0 ${-27 - rise * 14} C 24 ${-28 - rise * 14} 46 ${-4 - rise * 10} 40 22 C 30 34 -30 34 -40 22 Z`}
      fill={PALETTE.dough}
      stroke={ink}
      strokeWidth={5}
      strokeLinejoin="round"
    />
    <path d="M -20 -4 Q -8 6 4 -6" stroke={ink} strokeWidth={4} fill="none" strokeLinecap="round" />
    <path d="M 6 12 Q 16 18 26 6" stroke={ink} strokeWidth={4} fill="none" strokeLinecap="round" />
    <circle cx={-22} cy={14} r={2.6} fill="#E6CFA8" />
    <circle cx={18} cy={-10} r={2.6} fill="#E6CFA8" />
    <circle cx={-4} cy={18} r={2.2} fill="#E6CFA8" />
  </g>
);

export const ThermoIcon: React.FC = () => (
  <g>
    <rect x={-12} y={-44} width={24} height={66} rx={12} fill="#FFFFFF" stroke={ink} strokeWidth={5} />
    <rect x={-5} y={-24} width={10} height={44} rx={5} fill={PALETTE.tomato} />
    <circle cx={0} cy={28} r={17} fill={PALETTE.tomato} stroke={ink} strokeWidth={5} />
    <circle cx={-5} cy={23} r={4.5} fill="#FFFFFF" opacity={0.6} />
    <g stroke={ink} strokeWidth={4} strokeLinecap="round">
      <path d="M 16 -32 L 26 -32" />
      <path d="M 16 -18 L 23 -18" />
      <path d="M 16 -4 L 26 -4" />
    </g>
  </g>
);

export const TomatoIcon: React.FC = () => (
  <g>
    <circle cx={0} cy={8} r={34} fill={PALETTE.tomato} stroke={ink} strokeWidth={5} />
    <ellipse cx={-13} cy={-4} rx={7} ry={11} fill="#FFFFFF" opacity={0.45} transform="rotate(25 -13 -4)" />
    <path
      d="M 0 -24 L 9 -33 L 7 -21 L 21 -24 L 10 -15 L 15 -5 L 0 -13 L -15 -5 L -10 -15 L -21 -24 L -7 -21 L -9 -33 Z"
      fill="#1F7A3E"
      stroke={ink}
      strokeWidth={4}
      strokeLinejoin="round"
    />
    <path d="M 0 -25 Q 2 -36 8 -40" stroke={ink} strokeWidth={5} fill="none" strokeLinecap="round" />
  </g>
);

export const HourglassIcon: React.FC<{t?: number}> = ({t = 0.5}) => {
  const top = 1 - t; // sand left on top
  return (
    <g>
      <path
        d="M -24 -34 C -24 -8 -5 -6 -5 0 C -5 6 -24 8 -24 34 L 24 34 C 24 8 5 6 5 0 C 5 -6 24 -8 24 -34 Z"
        fill="#FFFFFF"
        stroke={ink}
        strokeWidth={4.5}
        strokeLinejoin="round"
      />
      {/* top sand */}
      <path
        d={`M ${-17 * (0.35 + 0.65 * top)} ${-4 - 22 * top} L ${17 * (0.35 + 0.65 * top)} ${-4 - 22 * top} C ${10 * top} -10 3 -6 0 -2 C -3 -6 ${-10 * top} -10 ${-17 * (0.35 + 0.65 * top)} ${-4 - 22 * top} Z`}
        fill={PALETTE.gold}
        opacity={top > 0.03 ? 1 : 0}
      />
      {t > 0.02 && t < 0.98 && <path d="M 0 -2 L 0 30" stroke={PALETTE.gold} strokeWidth={3} />}
      {/* bottom sand */}
      <path d={`M -20 31 Q 0 ${31 - 26 * t} 20 31 Z`} fill={PALETTE.gold} />
      <rect x={-32} y={-44} width={64} height={11} rx={5} fill="#9B6A3C" stroke={ink} strokeWidth={4.5} />
      <rect x={-32} y={33} width={64} height={11} rx={5} fill="#9B6A3C" stroke={ink} strokeWidth={4.5} />
    </g>
  );
};

export const Icon: React.FC<{kind: IconKind; t?: number}> = ({kind, t = 0.5}) => {
  switch (kind) {
    case 'dough':
      return <DoughIcon />;
    case 'thermo':
      return <ThermoIcon />;
    case 'tomato':
      return <TomatoIcon />;
    default:
      return <HourglassIcon t={t} />;
  }
};

/** Green pepper (side view), centred, ~90 wide. */
export const Pepper: React.FC<{x: number; y: number; s?: number; rot?: number}> = ({x, y, s = 1, rot = 0}) => (
  <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
    <path d="M -40 -6 C -30 -22 20 -20 38 -4 C 46 4 40 12 30 10 C 10 6 -20 14 -36 8 C -44 4 -44 0 -40 -6 Z" fill="#2C9A47" stroke={ink} strokeWidth={4.5} strokeLinejoin="round" />
    <path d="M -24 -6 C -6 -12 12 -12 28 -4" stroke="#7FD38E" strokeWidth={4} fill="none" strokeLinecap="round" opacity={0.8} />
    <path d="M -40 -4 Q -50 -10 -52 -20" stroke="#1F6B33" strokeWidth={6} fill="none" strokeLinecap="round" />
  </g>
);

export const Tomato: React.FC<{x: number; y: number; r?: number}> = ({x, y, r = 22}) => (
  <g transform={`translate(${x} ${y}) scale(${r / 34})`}>
    <TomatoIcon />
  </g>
);

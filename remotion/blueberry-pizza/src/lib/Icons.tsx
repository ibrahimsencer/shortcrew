import React from 'react';
import {IconKind, PALETTE} from '../config';

// Icons in a 100x100 box centred on 0,0. Thick ink, flat colour.
const ink = PALETTE.ink;
const st = {stroke: ink, strokeWidth: 6, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};

export const Icon: React.FC<{kind: IconKind}> = ({kind}) => {
  switch (kind) {
    case 'honey':
      return (
        <g {...st}>
          <path d="M -30 -18 Q -34 34 0 36 Q 34 34 30 -18 Z" fill={PALETTE.honey} />
          <rect x={-26} y={-34} width={52} height={18} rx={6} fill="#C9772B" />
          <path d="M -30 2 Q -15 12 0 2 Q 15 12 30 2" fill="none" stroke="#fff" strokeWidth={5} opacity={0.8} />
          <path d="M -14 14 q 2 10 0 14" fill="none" stroke="#fff" strokeWidth={4} opacity={0.7} />
        </g>
      );
    case 'dough':
      return (
        <g {...st}>
          <ellipse cx={0} cy={8} rx={38} ry={26} fill={PALETTE.dough} />
          <path d="M -20 0 Q -6 -12 10 -4" fill="none" strokeWidth={4} opacity={0.5} />
          <path d="M 18 -34 l 0 -6 M 30 -26 l 6 -4 M 4 -30 l -4 -6" strokeWidth={4} />
        </g>
      );
    case 'blueberry':
      return (
        <g {...st}>
          {[[-16, 8], [16, 8], [0, -16]].map(([x, y], k) => (
            <g key={k}>
              <circle cx={x} cy={y} r={19} fill={PALETTE.berry} />
              <path d={`M ${x - 5} ${y - 9} l 5 4 l 5 -4`} stroke="#B9B6FF" strokeWidth={4} fill="none" />
            </g>
          ))}
        </g>
      );
    case 'cloud':
      return (
        <g {...st}>
          <path d="M -36 16 a 16 16 0 0 1 4 -30 a 20 20 0 0 1 36 -8 a 16 16 0 0 1 28 14 a 13 13 0 0 1 -4 24 Z" fill="#fff" />
          <path d="M -12 -2 L 14 -2 L 1 22 Z" fill={PALETTE.honey} strokeWidth={4} />
          <circle cx={1} cy={5} r={3.5} fill={PALETTE.berry} stroke="none" />
        </g>
      );
    case 'cat':
      return (
        <g {...st}>
          <path d="M -30 -6 L -26 -36 L -8 -20 L 8 -20 L 26 -36 L 30 -6 Q 30 30 0 30 Q -30 30 -30 -6 Z" fill="#FFB25B" />
          <path d="M -14 2 l 6 0 M 8 2 l 6 0" strokeWidth={5} />
          <path d="M -6 14 Q 0 20 6 14" fill="none" strokeWidth={4} />
        </g>
      );
    case 'dog':
      return (
        <g {...st}>
          <ellipse cx={0} cy={4} rx={26} ry={28} fill="#E9C9A0" />
          <path d="M -24 -14 Q -42 -6 -34 22 Q -24 14 -20 0 Z" fill="#8B5A33" />
          <path d="M 24 -14 Q 42 -6 34 22 Q 24 14 20 0 Z" fill="#8B5A33" />
          <circle cx={-9} cy={-2} r={4} fill={ink} stroke="none" />
          <circle cx={9} cy={-2} r={4} fill={ink} stroke="none" />
          <ellipse cx={0} cy={12} rx={7} ry={5} fill={ink} />
        </g>
      );
    case 'bus':
      return (
        <g {...st}>
          <rect x={-36} y={-28} width={72} height={50} rx={10} fill="#FFC83D" />
          <rect x={-28} y={-20} width={22} height={16} rx={3} fill="#BDE7FF" strokeWidth={4} />
          <rect x={6} y={-20} width={22} height={16} rx={3} fill="#BDE7FF" strokeWidth={4} />
          <circle cx={-20} cy={24} r={8} fill={ink} />
          <circle cx={20} cy={24} r={8} fill={ink} />
        </g>
      );
    case 'boat':
      return (
        <g {...st}>
          <path d="M -38 4 L 38 4 L 24 24 L -24 24 Z" fill="#fff" />
          <path d="M 0 4 L 0 -32 L 26 -4 Z" fill="#fff" />
          <path d="M -40 34 q 10 -6 20 0 t 20 0 t 20 0 t 20 0" fill="none" stroke="#2A86AE" strokeWidth={5} />
        </g>
      );
    case 'ball':
      return (
        <g {...st}>
          <circle cx={0} cy={0} r={32} fill="#fff" />
          <path d="M -32 0 Q 0 -14 32 0" fill="none" stroke="#E8433A" strokeWidth={7} />
          <path d="M -26 18 Q 0 6 26 18" fill="none" stroke="#2F8CFF" strokeWidth={7} />
        </g>
      );
    case 'butterfly':
      return (
        <g {...st}>
          <path d="M 0 0 C -10 -40 -44 -34 -36 -6 C -44 20 -14 30 0 4 Z" fill="#FFD23F" />
          <path d="M 0 0 C 10 -40 44 -34 36 -6 C 44 20 14 30 0 4 Z" fill="#FFD23F" />
          <path d="M 0 -18 L 0 22" strokeWidth={7} />
        </g>
      );
    case 'kite':
      return (
        <g {...st}>
          <path d="M 0 -36 L 24 -4 L 0 30 L -24 -4 Z" fill="#FF5A4E" />
          <path d="M 0 -36 L 0 30 M -24 -4 L 24 -4" strokeWidth={4} />
          <path d="M 0 30 q 8 8 0 14 q -8 6 4 12" fill="none" strokeWidth={4} />
        </g>
      );
    case 'flower':
      return (
        <g {...st}>
          {[0, 72, 144, 216, 288].map((a) => (
            <ellipse key={a} cx={0} cy={-18} rx={11} ry={17} fill="#fff" transform={`rotate(${a})`} />
          ))}
          <circle cx={0} cy={0} r={12} fill={PALETTE.gold} />
        </g>
      );
    case 'bird':
      return (
        <g {...st}>
          <ellipse cx={0} cy={4} rx={28} ry={22} fill="#fff" />
          <path d="M -6 0 Q 4 -22 22 -6" fill="none" strokeWidth={5} />
          <path d="M 26 -2 L 40 4 L 26 10 Z" fill="#FFB703" strokeWidth={4} />
          <circle cx={14} cy={-4} r={3.5} fill={ink} stroke="none" />
        </g>
      );
    case 'snail':
      return (
        <g {...st}>
          <path d="M -36 24 L 34 24 Q 40 24 38 12 L 32 0" fill="#E9C9A0" />
          <circle cx={-2} cy={0} r={24} fill="#F2B880" />
          <path d="M -2 0 m -12 0 a 12 12 0 1 0 12 -12" fill="none" strokeWidth={5} />
          <path d="M 30 0 L 34 -18 M 36 2 L 44 -14" strokeWidth={4} />
        </g>
      );
  }
};

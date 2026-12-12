import React from 'react';
import {PALETTE} from '../config';

const ink = PALETTE.ink;

/** A boat-shaped pide with tomato and pepper, fresh out of the oven, drawn in a size x size square. */
export const PideArt: React.FC<{size: number; t?: number; bg?: boolean}> = ({size: W, t = 0, bg = true}) => {
  const u = (v: number) => v * W;
  const boat = (x0: number, x1: number, cy: number, h: number) =>
    `M ${u(x0)} ${u(cy)} Q ${u(x0 + (x1 - x0) * 0.2)} ${u(cy - h)} ${u((x0 + x1) / 2)} ${u(cy - h)} Q ${u(x1 - (x1 - x0) * 0.2)} ${u(cy - h)} ${u(x1)} ${u(cy)} Q ${u(x1 - (x1 - x0) * 0.2)} ${u(cy + h)} ${u((x0 + x1) / 2)} ${u(cy + h)} Q ${u(x0 + (x1 - x0) * 0.2)} ${u(cy + h)} ${u(x0)} ${u(cy)} Z`;
  const slices: [number, number][] = [
    [0.3, 0.6],
    [0.44, 0.54],
    [0.58, 0.61],
    [0.71, 0.55],
  ];
  const rings: [number, number, number][] = [
    [0.37, 0.53, 20],
    [0.51, 0.64, -15],
    [0.64, 0.52, 35],
    [0.24, 0.57, -10],
    [0.77, 0.6, 10],
  ];
  return (
    <g>
      {bg && (
        <>
          <defs>
            <radialGradient id={`pbg${Math.round(W)}`} cx="50%" cy="55%" r="70%">
              <stop offset="0%" stopColor="#FFF4DC" />
              <stop offset="100%" stopColor="#FFD79C" />
            </radialGradient>
          </defs>
          <rect x={0} y={0} width={W} height={W} fill={`url(#pbg${Math.round(W)})`} />
        </>
      )}
      {/* board */}
      <ellipse cx={u(0.5)} cy={u(0.66)} rx={u(0.48)} ry={u(0.2)} fill="#E3B27A" stroke={ink} strokeWidth={u(0.012)} />
      {/* crust */}
      <path d={boat(0.02, 0.98, 0.57, 0.25)} fill="#E9A752" stroke={ink} strokeWidth={u(0.014)} strokeLinejoin="round" />
      <path d={boat(0.07, 0.93, 0.555, 0.2)} fill="#F2BE6A" />
      {/* filling */}
      <path d={boat(0.15, 0.85, 0.575, 0.13)} fill="#D9482B" stroke="#A8321C" strokeWidth={u(0.008)} />
      {slices.map(([x, y], k) => (
        <g key={k}>
          <circle cx={u(x)} cy={u(y)} r={u(0.055)} fill={PALETTE.tomato} stroke="#A8321C" strokeWidth={u(0.006)} />
          <circle cx={u(x)} cy={u(y)} r={u(0.035)} fill="#FF7A5C" />
          {[0, 120, 240].map((a) => (
            <ellipse
              key={a}
              cx={u(x) + Math.cos((a * Math.PI) / 180) * u(0.014)}
              cy={u(y) + Math.sin((a * Math.PI) / 180) * u(0.014)}
              rx={u(0.006)}
              ry={u(0.009)}
              fill="#FFE2A8"
            />
          ))}
        </g>
      ))}
      {rings.map(([x, y, r], k) => (
        <ellipse key={k} cx={u(x)} cy={u(y)} rx={u(0.036)} ry={u(0.024)} transform={`rotate(${r} ${u(x)} ${u(y)})`} fill="none" stroke={PALETTE.pepper} strokeWidth={u(0.014)} />
      ))}
      {/* crust shine + browned spots */}
      <path d={`M ${u(0.18)} ${u(0.38)} Q ${u(0.5)} ${u(0.31)} ${u(0.82)} ${u(0.38)}`} stroke="#FFE1A3" strokeWidth={u(0.014)} fill="none" strokeLinecap="round" />
      {[0.15, 0.28, 0.72, 0.86].map((x, k) => (
        <circle key={k} cx={u(x)} cy={u(k % 2 ? 0.72 : 0.47)} r={u(0.008)} fill="#B8742F" />
      ))}
      {/* steam */}
      {[0.36, 0.5, 0.64].map((x, k) => (
        <path
          key={k}
          d={`M ${u(x)} ${u(0.27)} q ${u(0.035)} ${-u(0.05)} 0 ${-u(0.1)} q ${-u(0.035)} ${-u(0.05)} 0 ${-u(0.1)}`}
          stroke="#FFFFFF"
          strokeWidth={u(0.016)}
          fill="none"
          strokeLinecap="round"
          opacity={0.75 * (0.6 + 0.4 * Math.sin(t * 3 + k * 2))}
          transform={`translate(${Math.sin(t * 2 + k) * u(0.01)} ${-((t * 0.04 + k * 0.03) % 0.05) * W})`}
        />
      ))}
    </g>
  );
};

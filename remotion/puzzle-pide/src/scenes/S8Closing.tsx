import React from 'react';
import {AbsoluteFill} from 'remotion';
import {PALETTE, PIECES, SCENES} from '../config';
import {clamp, prog, sp, useSceneTime} from '../lib/anim';
import {FONT} from '../lib/Caption';
import {assembledPos, Piece} from '../lib/Puzzle';
import {Canvas} from '../lib/Sets';

const SC = SCENES.closing;
const C = {x: 540, y: 800, S: 170};

export const S8Closing: React.FC = () => {
  const t = useSceneTime();
  const inn = sp(t, 0, {damping: 13, stiffness: 90});
  const sway = Math.sin(t * 1.6) * 3;
  const lines = SC.caption.lines ?? [];
  return (
    <>
      <Canvas>
        <defs>
          <radialGradient id="cglow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFE7A3" stopOpacity={0.9} />
            <stop offset="100%" stopColor="#FFE7A3" stopOpacity={0} />
          </radialGradient>
        </defs>
        <circle cx={C.x} cy={C.y} r={330 + 15 * Math.sin(t * 2)} fill="url(#cglow)" opacity={inn} />
        <g transform={`translate(${C.x} ${C.y}) rotate(${sway}) scale(${0.6 + 0.4 * inn}) translate(${-C.x} ${-C.y})`} opacity={clamp(inn * 1.5)}>
          {PIECES.map((_, i) => {
            const [x, y] = assembledPos(i, C.x, C.y, C.S);
            return <Piece key={i} i={i} x={x} y={y} S={C.S} iconT={0.5} t={t} />;
          })}
        </g>
        {[0, 1, 2, 3, 4, 5].map((k) => {
          const a = (k / 6) * Math.PI * 2 + t * 0.4;
          const r = 260 + 20 * Math.sin(t * 2 + k);
          const s = 0.6 + 0.4 * Math.sin(t * 3 + k);
          return (
            <path
              key={k}
              d="M 0 -14 L 4 -4 L 14 0 L 4 4 L 0 14 L -4 4 L -14 0 L -4 -4 Z"
              fill={PALETTE.gold}
              stroke={PALETTE.ink}
              strokeWidth={2.5}
              transform={`translate(${C.x + Math.cos(a) * r} ${C.y + Math.sin(a) * r}) scale(${s * inn})`}
            />
          );
        })}
      </Canvas>
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <div style={{position: 'absolute', top: 1160, left: 60, right: 60, textAlign: 'center'}}>
          {lines.map((line, k) => {
            const a = SC.caption.at + k * 0.8;
            const p = sp(t, a, {damping: 15, stiffness: 120});
            const [first, ...rest] = line.split(' ');
            return (
              <div
                key={k}
                style={{
                  fontFamily: FONT,
                  fontWeight: 800,
                  fontSize: 66,
                  lineHeight: 1.25,
                  color: PALETTE.ink,
                  opacity: clamp(p * 1.4) * (t < a ? 0 : 1),
                  transform: `translateY(${(1 - p) * 30}px)`,
                  marginBottom: 14,
                }}
              >
                <span style={{fontWeight: 900, color: k === 0 ? PIECES[0].dark : PIECES[3].dark}}>{first}</span> {rest.join(' ')}
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </>
  );
};

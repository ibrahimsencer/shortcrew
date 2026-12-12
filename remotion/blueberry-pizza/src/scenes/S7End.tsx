import React from 'react';
import {AbsoluteFill} from 'remotion';
import {IconKind, PALETTE, SCENES} from '../config';
import {clamp, sp, useSceneTime} from '../lib/anim';
import {FONT} from '../lib/Caption';
import {assembledPos, Piece} from '../lib/Puzzle';
import {Canvas, Sparkle} from '../lib/Sets';

const SC = SCENES.end;
const B = SC.beats;
const ink = PALETTE.ink;
const C: [number, number] = [540, 960];
const S = 210;
const NEED: IconKind[] = ['honey', 'dough', 'blueberry', 'cloud'];
const REST: {id: IconKind; x: number; y: number}[] = [
  {id: 'dog', x: 120, y: 700},
  {id: 'bus', x: 960, y: 690},
  {id: 'cat', x: 110, y: 1180},
  {id: 'ball', x: 980, y: 1200},
  {id: 'kite', x: 170, y: 1560},
  {id: 'boat', x: 900, y: 1580},
  {id: 'bird', x: 330, y: 1720},
  {id: 'flower', x: 720, y: 1730},
];

const Line: React.FC<{t: number; at: number; top: number; size: number; color: string; children: React.ReactNode; card?: boolean}> = ({t, at, top, size, color, children, card}) => {
  const s = sp(t, at, {damping: 12, stiffness: 150});
  if (s <= 0.001) return null;
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top, display: 'flex', justifyContent: 'center'}}>
      <div
        style={{
          fontFamily: FONT,
          fontWeight: 900,
          fontSize: size,
          color,
          opacity: clamp(s * 1.5),
          transform: `translateY(${(1 - s) * 40}px) scale(${0.9 + 0.1 * s})`,
          ...(card ? {background: '#fff', border: `6px solid ${ink}`, borderRadius: 34, padding: '20px 40px', boxShadow: '0 10px 0 rgba(0,0,0,0.15)'} : {}),
        }}
      >
        {children}
      </div>
    </div>
  );
};

export const S7End: React.FC = () => {
  const t = useSceneTime();
  const snap = sp(t, B.lines[1], {damping: 9, stiffness: 220});
  return (
    <>
      <Canvas>
        <circle cx={C[0]} cy={C[1]} r={330} fill="#FFD36B" opacity={0.35} filter="url(#bigBlur)" />
        {REST.map((r, k) => (
          <Piece key={r.id} id={r.id} x={r.x + Math.sin(t * 1.3 + k) * 8} y={r.y + Math.cos(t * 1.1 + k) * 10} S={110} rot={Math.sin(t + k) * 12} opacity={0.32} />
        ))}
        <g transform={`translate(${C[0]} ${C[1]}) scale(${1 + 0.06 * Math.sin(snap * Math.PI)}) translate(${-C[0]} ${-C[1]})`}>
          {NEED.map((id) => {
            const [x, y] = assembledPos(id, C[0], C[1], S);
            return <Piece key={id} id={id} x={x} y={y} S={S} reveal={1} glow={0.5 + 0.3 * Math.sin(t * 3)} t={t} />;
          })}
        </g>
        {[0, 1, 2, 3].map((k) => {
          const a = t * 0.9 + (k * Math.PI) / 2;
          return <Sparkle key={k} x={C[0] + Math.cos(a) * 300} y={C[1] + Math.sin(a) * 280} r={24 * (0.6 + 0.4 * Math.sin(t * 5 + k))} />;
        })}
      </Canvas>
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <Line t={t} at={B.lines[0]} top={330} size={68} color="#8A8A8A">
          Hepsi birleşmez.
        </Line>
        <Line t={t} at={B.lines[1]} top={430} size={76} color="#5B26C4">
          Gerekenler birleşir.
        </Line>
        <Line t={t} at={B.ask} top={1330} size={64} color={ink} card>
          Bugün sen ne fark ettin?
        </Line>
      </AbsoluteFill>
    </>
  );
};

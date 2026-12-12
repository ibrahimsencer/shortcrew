import React from 'react';
import {COLLECTS, FLIGHT_S, IconKind, PALETTE} from '../config';
import {clamp, easeInOut, lerp, sp} from './anim';
import {Piece} from './Puzzle';

const ink = PALETTE.ink;

/** "!" pop above a point (kid notices something). */
export const Notice: React.FC<{t: number; at: number; x: number; y: number; dur?: number}> = ({t, at, x, y, dur = 0.9}) => {
  const u = t - at;
  if (u < 0 || u > dur) return null;
  const s = sp(t, at, {damping: 9, stiffness: 220}) * (1 - clamp((u - (dur - 0.15)) / 0.15));
  return (
    <g transform={`translate(${x} ${y}) scale(${s}) rotate(${Math.sin(u * 18) * 6 * (1 - clamp(u / 0.4))})`}>
      {[-1, 0, 1].map((k) => (
        <path key={k} d={`M ${k * 46} ${-40 + Math.abs(k) * 22} l ${k * 18} ${-14 + Math.abs(k) * 4}`} stroke={ink} strokeWidth={7} strokeLinecap="round" />
      ))}
      <circle cx={0} cy={0} r={34} fill={PALETTE.gold} stroke={ink} strokeWidth={6} />
      <path d="M 0 -18 L 0 6" stroke={ink} strokeWidth={10} strokeLinecap="round" />
      <circle cx={0} cy={18} r={5.5} fill={ink} />
    </g>
  );
};

/** A collected piece: pops out of the thing, hovers, then flies into the bag (to). */
export const FlyPiece: React.FC<{id: IconKind; t: number; at: number; from: [number, number]; to: [number, number]; S?: number}> = ({id, t, at, from, to, S = 120}) => {
  const u = t - at;
  if (u < 0 || u > FLIGHT_S + 0.35) return null;
  const pop = sp(t, at, {damping: 10, stiffness: 200});
  const hov: [number, number] = [from[0], from[1] - 70 * pop];
  const f = easeInOut(clamp((u - 0.25) / (FLIGHT_S - 0.25)));
  const ctrl: [number, number] = [(hov[0] + to[0]) / 2, Math.min(hov[1], to[1]) - 160];
  const bx = (1 - f) * (1 - f) * hov[0] + 2 * (1 - f) * f * ctrl[0] + f * f * to[0];
  const by = (1 - f) * (1 - f) * hov[1] + 2 * (1 - f) * f * ctrl[1] + f * f * to[1];
  const arrived = u >= FLIGHT_S;
  const burst = clamp((u - FLIGHT_S) / 0.35);
  return (
    <g>
      {!arrived && <Piece id={id} x={bx} y={by} S={S} scale={pop * lerp(1, 0.32, f)} rot={Math.sin(u * 6) * 10 + f * 340} />}
      {arrived && (
        <g transform={`translate(${to[0]} ${to[1]})`} opacity={1 - burst}>
          {[0, 1, 2, 3, 4, 5, 6, 7].map((k) => {
            const a = (k / 8) * Math.PI * 2;
            const r1 = 20 + burst * 60;
            return <circle key={k} cx={Math.cos(a) * r1} cy={Math.sin(a) * r1} r={7 * (1 - burst) + 2} fill={k % 2 ? PALETTE.gold : '#fff'} stroke={ink} strokeWidth={2} />;
          })}
        </g>
      )}
    </g>
  );
};

/** all collects of a scene, flying to a bag position that may move (fn of t) */
export const SceneCollects: React.FC<{scene: string; t: number; from: Partial<Record<IconKind, [number, number]>>; to: (t: number) => [number, number]}> = ({scene, t, from, to}) => (
  <g>
    {COLLECTS.filter((c) => c.scene === scene).map((c) => (
      <FlyPiece key={c.id} id={c.id} t={t} at={c.at} from={from[c.id] ?? [540, 900]} to={to(t)} />
    ))}
  </g>
);

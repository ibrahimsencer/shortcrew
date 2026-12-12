import React from 'react';
import {PALETTE} from '../config';

// Angles in degrees. dir(0) = up, dir(90) = forward (right when facing=1), dir(180) = down.
export type Pose = {
  lean: number; // torso, 0 = upright, + leans forward
  head: number; // extra head tilt
  a1: number; // front arm: forward swing from hanging (0 = down, 90 = forward, 180 = up)
  e1: number; // front elbow bend (forearm swings further forward)
  a2: number; // back arm
  e2: number;
  l1: number; // front thigh forward swing
  k1: number; // front knee bend (shin swings back)
  l2: number;
  k2: number;
  breathe?: number; // 0..1 chest rise
};

export const POSE: Record<string, Pose> = {
  stand: {lean: 0, head: 0, a1: 10, e1: 12, a2: -8, e2: 10, l1: 5, k1: 0, l2: -5, k2: 0},
  relaxed: {lean: 0, head: 2, a1: 6, e1: 8, a2: -6, e2: 8, l1: 4, k1: 0, l2: -4, k2: 0},
  knead: {lean: 12, head: 10, a1: 58, e1: 28, a2: 52, e2: 30, l1: 4, k1: 0, l2: -4, k2: 0},
  reach: {lean: 6, head: 0, a1: 82, e1: 4, a2: 20, e2: 30, l1: 6, k1: 0, l2: -6, k2: 0},
  point: {lean: 0, head: -6, a1: 135, e1: 0, a2: -6, e2: 10, l1: 5, k1: 0, l2: -5, k2: 0},
  wait: {lean: 0, head: 0, a1: -12, e1: 70, a2: -16, e2: 70, l1: 4, k1: 0, l2: -4, k2: 0}, // hands behind back
  tired: {lean: 10, head: 14, a1: 4, e1: 4, a2: -2, e2: 4, l1: 6, k1: 6, l2: -6, k2: 6},
};

export const mixPose = (a: Pose, b: Pose, t: number): Pose => {
  const o: any = {};
  for (const k of Object.keys(a) as (keyof Pose)[]) {
    o[k] = (a[k] ?? 0) + ((b[k] ?? 0) - (a[k] ?? 0)) * t;
  }
  return o as Pose;
};

/** Walk cycle. phase in radians. */
export const walkPose = (phase: number, amp = 1): Pose => {
  const s = Math.sin(phase);
  return {
    lean: 4 * amp,
    head: 0,
    a1: -24 * s * amp + 4,
    e1: 18 + 10 * Math.max(0, -s) * amp,
    a2: 24 * s * amp + 4,
    e2: 18 + 10 * Math.max(0, s) * amp,
    l1: 26 * s * amp,
    k1: 34 * Math.max(0, -Math.sin(phase - 0.9)) * amp + 4,
    l2: -26 * s * amp,
    k2: 34 * Math.max(0, Math.sin(phase - 0.9)) * amp + 4,
  };
};
export const walkBob = (phase: number, amp = 1) => -Math.abs(Math.cos(phase)) * 7 * amp;

export const DIM = {torso: 175, upper: 82, fore: 78, thigh: 105, shin: 100, headR: 42, neck: 8, shoulder: 20};

type V = [number, number];
const rad = (d: number) => (d * Math.PI) / 180;
const dir = (d: number): V => [Math.sin(rad(d)), -Math.cos(rad(d))];
const add = (a: V, b: V, k = 1): V => [a[0] + b[0] * k, a[1] + b[1] * k];

export function joints(p: Pose) {
  const hip: V = [0, 0];
  const torso = DIM.torso * (1 + 0.025 * (p.breathe ?? 0));
  const neck = add(hip, dir(p.lean), torso);
  const headAng = p.lean + p.head;
  const head = add(neck, dir(headAng), DIM.neck + DIM.headR);
  const sh = add(neck, dir(p.lean + 180), DIM.shoulder - 4 * (p.breathe ?? 0));
  const arm = (a: number, e: number) => {
    const ua = p.lean + 180 - a;
    const el = add(sh, dir(ua), DIM.upper);
    const hand = add(el, dir(ua - e), DIM.fore);
    return {el, hand, ang: ua - e};
  };
  const leg = (l: number, k: number) => {
    const th = 180 - l;
    const knee = add(hip, dir(th), DIM.thigh);
    const sa = th + k;
    const foot = add(knee, dir(sa), DIM.shin);
    const toe = add(foot, dir(sa - 90), 20);
    return {knee, foot, toe};
  };
  return {hip, neck, head, headAng, sh, arm1: arm(p.a1, p.e1), arm2: arm(p.a2, p.e2), leg1: leg(p.l1, p.k1), leg2: leg(p.l2, p.k2)};
}

/** World position of a joint, for attaching props. */
export const worldOf = (pt: V, x: number, y: number, s: number, facing: number): V => [x + pt[0] * s * facing, y + pt[1] * s];

export type Eyes = 'open' | 'wide' | 'closed' | 'happy' | 'sleep' | 'tired' | 'side';
export type Mouth = 'smile' | 'bigSmile' | 'neutral' | 'frown' | 'yawn' | 'o' | 'chew' | 'flat';
export type Face = {
  eyes?: Eyes;
  mouth?: Mouth;
  brows?: 'none' | 'raised' | 'tired' | 'focus';
  look?: number; // horizontal shift of features: 0 = front, 14 = profile
  sweat?: boolean;
  blush?: boolean;
};

const ink = PALETTE.ink;

const Eye: React.FC<{x: number; kind: Eyes}> = ({x, kind}) => {
  const st = {stroke: ink, strokeWidth: 4.5, fill: 'none', strokeLinecap: 'round' as const};
  switch (kind) {
    case 'wide':
      return <circle cx={x} cy={-6} r={7} fill={ink} />;
    case 'closed':
      return <path d={`M ${x - 8} -6 Q ${x} 1 ${x + 8} -6`} {...st} />;
    case 'happy':
      return <path d={`M ${x - 8} -3 Q ${x} -12 ${x + 8} -3`} {...st} />;
    case 'sleep':
      return <path d={`M ${x - 8} -4 L ${x + 8} -4`} {...st} />;
    case 'tired':
      return (
        <g>
          <circle cx={x} cy={-3} r={5} fill={ink} />
          <path d={`M ${x - 9} -8 L ${x + 8} -6`} {...st} />
        </g>
      );
    case 'side':
      return <circle cx={x + 2.5} cy={-6} r={5.5} fill={ink} />;
    default:
      return <circle cx={x} cy={-6} r={5.5} fill={ink} />;
  }
};

const MouthShape: React.FC<{x: number; kind: Mouth}> = ({x, kind}) => {
  const st = {stroke: ink, strokeWidth: 4.5, fill: 'none', strokeLinecap: 'round' as const};
  const y = 17;
  switch (kind) {
    case 'bigSmile':
      return <path d={`M ${x - 13} ${y - 3} Q ${x} ${y + 16} ${x + 13} ${y - 3} Z`} fill={ink} stroke={ink} strokeWidth={3} strokeLinejoin="round" />;
    case 'neutral':
      return <path d={`M ${x - 7} ${y} L ${x + 7} ${y}`} {...st} />;
    case 'flat':
      return <path d={`M ${x - 9} ${y + 1} L ${x + 9} ${y - 1}`} {...st} />;
    case 'frown':
      return <path d={`M ${x - 9} ${y + 4} Q ${x} ${y - 4} ${x + 9} ${y + 4}`} {...st} />;
    case 'yawn':
      return <ellipse cx={x} cy={y + 2} rx={8} ry={11} fill={ink} />;
    case 'o':
      return <ellipse cx={x} cy={y + 1} rx={5.5} ry={7} fill={ink} />;
    case 'chew':
      return <ellipse cx={x} cy={y} rx={9} ry={4} fill={ink} />;
    default:
      return <path d={`M ${x - 10} ${y - 2} Q ${x} ${y + 9} ${x + 10} ${y - 2}`} {...st} />;
  }
};

export const FaceView: React.FC<{face: Face; r: number}> = ({face, r}) => {
  const L = face.look ?? 14;
  const e1 = L - 11;
  const e2 = L + 11;
  const eyes = face.eyes ?? 'open';
  const st = {stroke: ink, strokeWidth: 4, fill: 'none', strokeLinecap: 'round' as const};
  return (
    <g>
      <Eye x={e1} kind={eyes} />
      <Eye x={e2} kind={eyes} />
      {face.brows === 'raised' && (
        <g>
          <path d={`M ${e1 - 7} -20 Q ${e1} -26 ${e1 + 7} -20`} {...st} />
          <path d={`M ${e2 - 7} -20 Q ${e2} -26 ${e2 + 7} -20`} {...st} />
        </g>
      )}
      {face.brows === 'tired' && (
        <g>
          <path d={`M ${e1 - 8} -16 L ${e1 + 6} -20`} {...st} />
          <path d={`M ${e2 - 6} -20 L ${e2 + 8} -16`} {...st} />
        </g>
      )}
      {face.brows === 'focus' && (
        <g>
          <path d={`M ${e1 - 7} -20 L ${e1 + 7} -17`} {...st} />
          <path d={`M ${e2 - 7} -17 L ${e2 + 7} -20`} {...st} />
        </g>
      )}
      <MouthShape x={L} kind={face.mouth ?? 'smile'} />
      {face.blush && (
        <g opacity={0.45}>
          <ellipse cx={e1 - 6} cy={8} rx={7} ry={4} fill="#FF7A7A" />
          <ellipse cx={e2 + 6} cy={8} rx={7} ry={4} fill="#FF7A7A" />
        </g>
      )}
      {face.sweat && (
        <path
          d={`M ${r * 0.95} ${-r * 0.55} q -7 12 0 16 q 7 -4 0 -16 z`}
          fill="#8FD0FF"
          stroke={ink}
          strokeWidth={3}
          transform={`scale(1.4) translate(${-r * 0.25} 0)`}
        />
      )}
    </g>
  );
};

export type StickProps = {
  x: number;
  y: number; // hip
  s?: number;
  facing?: 1 | -1;
  pose: Pose;
  face?: Face;
  hair?: 'bun' | null;
  skirt?: boolean;
  glasses?: boolean;
  cap?: boolean;
  apron?: string;
  feet?: boolean;
  sw?: number;
  /** extra drawing inside the figure's local frame, drawn on top (props in hands) */
  front?: (j: ReturnType<typeof joints>) => React.ReactNode;
  back?: (j: ReturnType<typeof joints>) => React.ReactNode;
};

const pl = (pts: V[]) => 'M ' + pts.map((p) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`).join(' L ');

export const StickFigure: React.FC<StickProps> = ({
  x,
  y,
  s = 1.2,
  facing = 1,
  pose,
  face = {},
  hair = null,
  skirt = false,
  glasses = false,
  cap = false,
  apron,
  feet = true,
  sw = 10,
  front,
  back,
}) => {
  const j = joints(pose);
  const R = DIM.headR;
  const line = {stroke: ink, strokeWidth: sw, fill: 'none', strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
  const legPts = (l: typeof j.leg1) => (feet ? [j.hip, l.knee, l.foot, l.toe] : [j.hip, l.knee, l.foot]);
  const waist = add(j.hip, dir(pose.lean), 46);
  const skirtPath = (() => {
    const a = pose.lean;
    const down = dir(a + 180);
    const side = dir(a + 90);
    const top = waist;
    const L = 128;
    const p1 = add(top, side, -24);
    const p2 = add(top, side, 24);
    const p3 = add(add(top, down, L), side, 74);
    const p4 = add(add(top, down, L), side, -74);
    const c3: V = add(add(top, down, L + 12), side, 0);
    return `M ${p1[0]} ${p1[1]} L ${p2[0]} ${p2[1]} L ${p3[0]} ${p3[1]} Q ${c3[0]} ${c3[1]} ${p4[0]} ${p4[1]} Z`;
  })();
  return (
    <g transform={`translate(${x} ${y}) scale(${facing * s} ${s})`}>
      {back?.(j)}
      {/* back limbs */}
      <path d={pl([j.sh, j.arm2.el, j.arm2.hand])} {...line} opacity={0.92} />
      <path d={pl(legPts(j.leg2))} {...line} />
      <path d={pl(legPts(j.leg1))} {...line} />
      {skirt && (
        <g>
          <path d={skirtPath} fill={ink} stroke={ink} strokeWidth={6} strokeLinejoin="round" />
        </g>
      )}
      {/* torso */}
      <path d={pl([j.hip, j.neck])} {...line} />
      {apron && (
        <path
          d={(() => {
            const a = pose.lean;
            const up = dir(a);
            const side = dir(a + 90);
            const t = add(j.hip, up, 140);
            const b = add(j.hip, up, -60);
            const p1 = add(t, side, 6);
            const p2 = add(t, side, 34);
            const p3 = add(b, side, 46);
            const p4 = add(b, side, 4);
            return `M ${p1[0]} ${p1[1]} L ${p2[0]} ${p2[1]} L ${p3[0]} ${p3[1]} L ${p4[0]} ${p4[1]} Z`;
          })()}
          fill={apron}
          stroke={ink}
          strokeWidth={5}
          strokeLinejoin="round"
        />
      )}
      {/* head */}
      <g transform={`translate(${j.head[0]} ${j.head[1]}) rotate(${j.headAng})`}>
        {hair === 'bun' && (
          <g>
            <circle cx={-R * 0.72} cy={-R * 0.78} r={19} fill={ink} />
            <path d={`M ${-R * 0.9} ${-R * 0.2} Q ${-R * 1.35} ${R * 0.6} ${-R * 1.0} ${R * 1.05}`} stroke={ink} strokeWidth={10} fill="none" strokeLinecap="round" />
          </g>
        )}
        <circle cx={0} cy={0} r={R} fill={PALETTE.paper} stroke={ink} strokeWidth={sw * 0.95} />
        {hair === 'bun' && (
          <path
            d={`M ${-R - 3} 4 A ${R + 3} ${R + 3} 0 0 1 ${R + 3} -2 Q ${R * 0.4} ${-R * 0.62} ${-R * 0.05} ${-R * 0.42} Q ${-R * 0.5} ${-R * 0.05} ${-R - 3} 4 Z`}
            fill={ink}
          />
        )}
        {cap && (
          <g>
            <path d={`M ${-R - 4} ${-R * 0.25} A ${R + 4} ${R + 4} 0 0 1 ${R + 4} ${-R * 0.25} Z`} fill="#3D6FB6" stroke={ink} strokeWidth={6} strokeLinejoin="round" />
            <path d={`M ${R * 0.2} ${-R * 0.25} L ${R + 30} ${-R * 0.2}`} stroke={ink} strokeWidth={10} strokeLinecap="round" />
          </g>
        )}
        <FaceView face={face} r={R} />
        {glasses && (
          <g fill="none" stroke={ink} strokeWidth={4}>
            <circle cx={(face.look ?? 14) - 11} cy={-5} r={10} />
            <circle cx={(face.look ?? 14) + 11} cy={-5} r={10} />
            <path d={`M ${(face.look ?? 14) - 1} -6 L ${(face.look ?? 14) + 1} -6`} />
          </g>
        )}
      </g>
      {/* front arm */}
      <path d={pl([j.sh, j.arm1.el, j.arm1.hand])} {...line} />
      {front?.(j)}
    </g>
  );
};

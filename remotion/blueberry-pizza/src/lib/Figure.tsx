import React from 'react';
import {PALETTE} from '../config';

// Angles in degrees. dir(0) = up, dir(90) = forward (right when facing=1), dir(180) = down.
export type Pose = {
  lean: number;
  head: number;
  a1: number; // front arm swing from hanging (0 down, 90 forward, 180 up)
  e1: number; // front elbow bend
  a2: number;
  e2: number;
  l1: number; // front thigh swing
  k1: number; // front knee bend
  l2: number;
  k2: number;
};

export type Dims = {torso: number; upper: number; fore: number; thigh: number; shin: number; headR: number; neck: number; shoulder: number};
export const ADULT: Dims = {torso: 175, upper: 82, fore: 78, thigh: 105, shin: 100, headR: 42, neck: 8, shoulder: 20};
export const KID: Dims = {torso: 108, upper: 56, fore: 52, thigh: 64, shin: 60, headR: 66, neck: 4, shoulder: 12};

export const POSE: Record<string, Pose> = {
  stand: {lean: 0, head: 0, a1: 12, e1: 14, a2: -10, e2: 12, l1: 6, k1: 0, l2: -6, k2: 0},
  sit: {lean: 4, head: 4, a1: 30, e1: 40, a2: 24, e2: 44, l1: 85, k1: 85, l2: 80, k2: 85},
  watch: {lean: 6, head: -4, a1: 8, e1: 30, a2: -6, e2: 20, l1: 6, k1: 0, l2: -6, k2: 0},
  reach: {lean: 10, head: 4, a1: 80, e1: 8, a2: 20, e2: 30, l1: 8, k1: 0, l2: -6, k2: 0},
  eat: {lean: 2, head: -4, a1: 120, e1: 120, a2: 10, e2: 20, l1: 6, k1: 0, l2: -6, k2: 0},
  cheer: {lean: -4, head: -10, a1: 160, e1: -10, a2: 200, e2: 10, l1: 14, k1: 10, l2: -14, k2: 10},
  arms: {lean: -2, head: -4, a1: 22, e1: 80, a2: 16, e2: 86, l1: 5, k1: 0, l2: -5, k2: 0}, // arms crossed (side view)
  offer: {lean: 6, head: 0, a1: 72, e1: 0, a2: -6, e2: 14, l1: 6, k1: 0, l2: -6, k2: 0},
  pout: {lean: 10, head: 14, a1: 40, e1: 70, a2: 30, e2: 80, l1: 85, k1: 85, l2: 80, k2: 85},
  lean_back: {lean: -38, head: -10, a1: -40, e1: -20, a2: -50, e2: -20, l1: 80, k1: 30, l2: 70, k2: 40},
};

export const mixPose = (a: Pose, b: Pose, t: number): Pose => {
  const o: any = {};
  for (const k of Object.keys(a) as (keyof Pose)[]) o[k] = a[k] + (b[k] - a[k]) * t;
  return o as Pose;
};

/** Bouncy kid walk. phase in radians. */
export const walkPose = (phase: number, amp = 1): Pose => {
  const s = Math.sin(phase);
  return {
    lean: 5 * amp,
    head: -2 * Math.cos(phase * 2) * amp,
    a1: -34 * s * amp + 6,
    e1: 24 + 16 * Math.max(0, -s) * amp,
    a2: 34 * s * amp + 6,
    e2: 24 + 16 * Math.max(0, s) * amp,
    l1: 30 * s * amp,
    k1: 44 * Math.max(0, -Math.sin(phase - 0.9)) * amp + 4,
    l2: -30 * s * amp,
    k2: 44 * Math.max(0, Math.sin(phase - 0.9)) * amp + 4,
  };
};
export const walkBob = (phase: number, amp = 1) => -Math.abs(Math.cos(phase)) * 12 * amp;
export const runPose = (phase: number): Pose => {
  const p = walkPose(phase, 1.5);
  return {...p, lean: 16, a1: p.a1 + 20, e1: 70, a2: p.a2 + 20, e2: 70};
};

type V = [number, number];
const rad = (d: number) => (d * Math.PI) / 180;
export const dir = (d: number): V => [Math.sin(rad(d)), -Math.cos(rad(d))];
export const add = (a: V, b: V, k = 1): V => [a[0] + b[0] * k, a[1] + b[1] * k];

export function joints(p: Pose, D: Dims) {
  const hip: V = [0, 0];
  const neck = add(hip, dir(p.lean), D.torso);
  const headAng = p.lean + p.head;
  const head = add(neck, dir(headAng), D.neck + D.headR);
  const sh = add(neck, dir(p.lean + 180), D.shoulder);
  const arm = (a: number, e: number) => {
    const ua = p.lean + 180 - a;
    const el = add(sh, dir(ua), D.upper);
    const hand = add(el, dir(ua - e), D.fore);
    return {el, hand, ang: ua - e};
  };
  const leg = (l: number, k: number) => {
    const th = 180 - l;
    const knee = add(hip, dir(th), D.thigh);
    const sa = th + k;
    const foot = add(knee, dir(sa), D.shin);
    const toe = add(foot, dir(sa - 90), D.headR > 50 ? 16 : 20);
    return {knee, foot, toe, sa};
  };
  return {hip, neck, head, headAng, sh, arm1: arm(p.a1, p.e1), arm2: arm(p.a2, p.e2), leg1: leg(p.l1, p.k1), leg2: leg(p.l2, p.k2)};
}
export type Joints = ReturnType<typeof joints>;

/** Local point -> world (same transform as the figure: translate, rotate, scale, facing). */
export const worldOf = (pt: V, x: number, y: number, s: number, facing: number, rot = 0): V => {
  const lx = pt[0] * s * facing;
  const ly = pt[1] * s;
  const c = Math.cos(rad(rot));
  const si = Math.sin(rad(rot));
  return [x + lx * c - ly * si, y + lx * si + ly * c];
};

/** Backpack centre in local coordinates. */
export const bagLocal = (p: Pose, D: Dims): V => {
  const up = dir(p.lean);
  const back = dir(p.lean - 90);
  return add(add([0, 0], up, D.torso * 0.5), back, 34);
};

export type Eyes = 'open' | 'wide' | 'closed' | 'happy' | 'sleep' | 'side' | 'star' | 'heart' | 'up' | 'squint';
export type Mouth = 'smile' | 'bigSmile' | 'neutral' | 'frown' | 'o' | 'bigO' | 'chew' | 'flat' | 'pout' | 'drool' | 'full';
export type Face = {
  eyes?: Eyes;
  mouth?: Mouth;
  brows?: 'none' | 'raised' | 'focus' | 'worried' | 'skeptic';
  look?: number; // feature shift: 0 front, 14 profile
  lips?: string; // mouth tint (blueberry!)
  blush?: number; // 0..1
};

const ink = PALETTE.ink;

const Star: React.FC<{x: number; y: number; r: number; fill: string}> = ({x, y, r, fill}) => {
  const pts: string[] = [];
  for (let k = 0; k < 10; k++) {
    const a = (k * Math.PI) / 5 - Math.PI / 2;
    const rr = k % 2 ? r * 0.45 : r;
    pts.push(`${(x + Math.cos(a) * rr).toFixed(1)},${(y + Math.sin(a) * rr).toFixed(1)}`);
  }
  return <polygon points={pts.join(' ')} fill={fill} stroke={ink} strokeWidth={2.5} strokeLinejoin="round" />;
};

export const Heart: React.FC<{x: number; y: number; r: number; fill?: string; sw?: number}> = ({x, y, r, fill = '#FF4D6D', sw = 2.5}) => (
  <path
    d={`M ${x} ${y + r * 0.9} C ${x - r * 1.6} ${y - r * 0.2} ${x - r * 0.8} ${y - r * 1.3} ${x} ${y - r * 0.45} C ${x + r * 0.8} ${y - r * 1.3} ${x + r * 1.6} ${y - r * 0.2} ${x} ${y + r * 0.9} Z`}
    fill={fill}
    stroke={ink}
    strokeWidth={sw}
    strokeLinejoin="round"
  />
);

const Eye: React.FC<{x: number; kind: Eyes; big: boolean}> = ({x, kind, big}) => {
  const st = {stroke: ink, strokeWidth: 4.5, fill: 'none', strokeLinecap: 'round' as const};
  const r = big ? 7.2 : 5.5;
  const hl = big ? <circle cx={x - 2.2} cy={-8.6} r={2.4} fill="#fff" /> : null;
  switch (kind) {
    case 'wide':
      return (
        <g>
          <circle cx={x} cy={-6} r={r + 2.8} fill="#fff" stroke={ink} strokeWidth={3} />
          <circle cx={x + 1} cy={-6} r={r * 0.62} fill={ink} />
        </g>
      );
    case 'closed':
      return <path d={`M ${x - 8} -6 Q ${x} 1 ${x + 8} -6`} {...st} />;
    case 'happy':
      return <path d={`M ${x - 8} -3 Q ${x} -13 ${x + 8} -3`} {...st} />;
    case 'squint':
      return <path d={`M ${x - 8} -8 L ${x + 4} -5 L ${x - 8} -2`} {...st} />;
    case 'sleep':
      return <path d={`M ${x - 8} -4 L ${x + 8} -4`} {...st} />;
    case 'side':
      return (
        <g>
          <circle cx={x + 3} cy={-6} r={r} fill={ink} />
          {big && <circle cx={x + 1} cy={-8.4} r={2.2} fill="#fff" />}
        </g>
      );
    case 'up':
      return (
        <g>
          <circle cx={x + 1} cy={-9} r={r} fill={ink} />
          {big && <circle cx={x - 1} cy={-11.4} r={2.2} fill="#fff" />}
        </g>
      );
    case 'star':
      return <Star x={x} y={-6} r={11} fill={PALETTE.gold} />;
    case 'heart':
      return <Heart x={x} y={-6} r={8} />;
    default:
      return (
        <g>
          <circle cx={x} cy={-6} r={r} fill={ink} />
          {hl}
        </g>
      );
  }
};

const MouthShape: React.FC<{x: number; kind: Mouth; lips?: string}> = ({x, kind, lips}) => {
  const c = lips ?? ink;
  const st = {stroke: c, strokeWidth: 4.5, fill: 'none', strokeLinecap: 'round' as const};
  const y = 17;
  switch (kind) {
    case 'bigSmile':
      return (
        <g>
          <path d={`M ${x - 13} ${y - 3} Q ${x} ${y + 17} ${x + 13} ${y - 3} Z`} fill={c} stroke={c} strokeWidth={3} strokeLinejoin="round" />
          <path d={`M ${x - 6} ${y + 7} Q ${x} ${y + 3} ${x + 6} ${y + 7}`} stroke="#FF7A8A" strokeWidth={4} fill="none" strokeLinecap="round" />
        </g>
      );
    case 'neutral':
      return <path d={`M ${x - 7} ${y} L ${x + 7} ${y}`} {...st} />;
    case 'flat':
      return <path d={`M ${x - 9} ${y + 1} L ${x + 9} ${y - 1}`} {...st} />;
    case 'frown':
      return <path d={`M ${x - 9} ${y + 4} Q ${x} ${y - 4} ${x + 9} ${y + 4}`} {...st} />;
    case 'pout':
      return <path d={`M ${x - 7} ${y + 3} Q ${x - 3} ${y - 3} ${x} ${y + 1} Q ${x + 3} ${y - 3} ${x + 7} ${y + 3}`} {...st} />;
    case 'o':
      return <ellipse cx={x} cy={y + 1} rx={5.5} ry={7} fill={c} />;
    case 'bigO':
      return <ellipse cx={x} cy={y + 3} rx={9} ry={12} fill={c} />;
    case 'chew':
      return <ellipse cx={x} cy={y} rx={9} ry={4} fill={c} />;
    case 'full':
      return (
        <g>
          <path d={`M ${x - 6} ${y} L ${x + 6} ${y}`} {...st} />
        </g>
      );
    case 'drool':
      return (
        <g>
          <ellipse cx={x} cy={y + 2} rx={8} ry={9} fill={c} />
          <path d={`M ${x + 5} ${y + 9} q 3 10 0 14 q -4 -3 0 -14 z`} fill="#9FDBFF" stroke={ink} strokeWidth={2} />
        </g>
      );
    default:
      return <path d={`M ${x - 10} ${y - 2} Q ${x} ${y + 9} ${x + 10} ${y - 2}`} {...st} />;
  }
};

export const FaceView: React.FC<{face: Face; big: boolean}> = ({face, big}) => {
  const L = face.look ?? 14;
  const e1 = L - 12;
  const e2 = L + 12;
  const eyes = face.eyes ?? 'open';
  const st = {stroke: ink, strokeWidth: 4, fill: 'none', strokeLinecap: 'round' as const};
  const b = face.brows ?? 'none';
  const blush = face.blush ?? (big ? 0.5 : 0);
  return (
    <g>
      {blush > 0 && (
        <g opacity={blush}>
          <ellipse cx={e1 - 7} cy={7} rx={8} ry={4.5} fill="#FF7A7A" />
          <ellipse cx={e2 + 7} cy={7} rx={8} ry={4.5} fill="#FF7A7A" />
        </g>
      )}
      <Eye x={e1} kind={eyes} big={big} />
      <Eye x={e2} kind={eyes} big={big} />
      {b === 'raised' && (
        <g>
          <path d={`M ${e1 - 7} -22 Q ${e1} -28 ${e1 + 7} -22`} {...st} />
          <path d={`M ${e2 - 7} -22 Q ${e2} -28 ${e2 + 7} -22`} {...st} />
        </g>
      )}
      {b === 'focus' && (
        <g>
          <path d={`M ${e1 - 7} -21 L ${e1 + 7} -17`} {...st} />
          <path d={`M ${e2 - 7} -17 L ${e2 + 7} -21`} {...st} />
        </g>
      )}
      {b === 'worried' && (
        <g>
          <path d={`M ${e1 - 7} -17 L ${e1 + 7} -22`} {...st} />
          <path d={`M ${e2 - 7} -22 L ${e2 + 7} -17`} {...st} />
        </g>
      )}
      {b === 'skeptic' && (
        <g>
          <path d={`M ${e1 - 7} -18 L ${e1 + 7} -18`} {...st} />
          <path d={`M ${e2 - 7} -24 Q ${e2} -31 ${e2 + 8} -25`} {...st} />
        </g>
      )}
      <MouthShape x={L} kind={face.mouth ?? 'smile'} lips={face.lips} />
    </g>
  );
};

/** Backpack drawing, centred on 0,0. open: 0..1 flap opens. */
export const BagShape: React.FC<{color?: string; open?: number}> = ({color = PALETTE.bag, open = 0}) => (
  <g>
    <rect x={-34} y={-46} width={64} height={88} rx={20} fill={color} stroke={ink} strokeWidth={6} />
    <rect x={-22} y={8} width={38} height={24} rx={8} fill={PALETTE.bagDark} stroke={ink} strokeWidth={4} />
    {open < 0.5 && <path d="M -8 -46 l 10 -14 l 12 8 z" fill="#8E4DFF" stroke={ink} strokeWidth={4} strokeLinejoin="round" />}
    <g transform={`rotate(${-open * 150} -34 -12)`}>
      <path d="M -34 -12 Q -36 -48 -2 -48 Q 32 -48 30 -12 Q -2 -2 -34 -12 Z" fill={color} stroke={ink} strokeWidth={5} strokeLinejoin="round" />
    </g>
    {open > 0.3 && <ellipse cx={-2} cy={-14} rx={26} ry={7} fill="#3A2A10" opacity={open} />}
  </g>
);

export type FigProps = {
  x: number;
  y: number; // hip
  s?: number;
  facing?: 1 | -1;
  rot?: number;
  pose: Pose;
  face?: Face;
  kid?: boolean;
  hair?: 'bun' | 'cowlick' | 'bald' | null;
  hat?: 'chef' | null;
  mustache?: boolean;
  glasses?: boolean;
  skirt?: string;
  apron?: string;
  shirt?: string;
  shorts?: string;
  bag?: string | null; // backpack colour
  sw?: number;
  front?: (j: Joints) => React.ReactNode;
  back?: (j: Joints) => React.ReactNode;
  overHead?: (j: Joints) => React.ReactNode;
};

const pl = (pts: V[]) => 'M ' + pts.map((p) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`).join(' L ');
const mid = (a: V, b: V, k: number): V => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k];

export const Figure: React.FC<FigProps> = (props) => {
  const {x, y, s = 1.2, facing = 1, rot = 0, pose, face = {}, kid = false, sw = 10} = props;
  const D = kid ? KID : ADULT;
  const j = joints(pose, D);
  const R = D.headR;
  const fk = kid ? 1.42 : 1; // face scale
  const line = {stroke: ink, strokeWidth: sw, fill: 'none', strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
  const up = dir(pose.lean);
  const side = dir(pose.lean + 90);

  const leg = (l: typeof j.leg1) => (
    <g>
      <path d={pl([j.hip, l.knee, l.foot])} {...line} />
      {kid ? (
        <g transform={`translate(${(l.foot[0] + l.toe[0]) / 2} ${(l.foot[1] + l.toe[1]) / 2}) rotate(${l.sa - 180})`}>
          <ellipse cx={0} cy={-2} rx={19} ry={11} fill={ink} />
          <path d="M -15 6 L 16 6" stroke="#fff" strokeWidth={3} strokeLinecap="round" opacity={0.85} />
        </g>
      ) : (
        <path d={pl([l.foot, l.toe])} {...line} />
      )}
      {props.shorts && <path d={pl([j.hip, mid(j.hip, l.knee, 0.55)])} stroke={props.shorts} strokeWidth={30} strokeLinecap="round" />}
    </g>
  );
  const arm = (a: typeof j.arm1, front: boolean) => (
    <g>
      <path d={pl([j.sh, a.el, a.hand])} {...line} opacity={front ? 1 : 0.95} />
      {props.shirt && <path d={pl([j.sh, mid(j.sh, a.el, 0.5)])} stroke={props.shirt} strokeWidth={22} strokeLinecap="round" />}
      {props.shirt && <path d={pl([j.sh, mid(j.sh, a.el, 0.5)])} stroke={ink} strokeWidth={22} strokeLinecap="round" fill="none" opacity={0} />}
      {kid && <circle cx={a.hand[0]} cy={a.hand[1]} r={8} fill={ink} />}
    </g>
  );

  // shirt / dress / apron shapes
  const quad = (tw: number, bw: number, topUp: number, botUp: number) => {
    const t = add(j.hip, up, topUp);
    const b = add(j.hip, up, botUp);
    const p = [add(t, side, -tw), add(t, side, tw), add(b, side, bw), add(b, side, -bw)];
    return `M ${p[0][0]} ${p[0][1]} L ${p[1][0]} ${p[1][1]} L ${p[2][0]} ${p[2][1]} L ${p[3][0]} ${p[3][1]} Z`;
  };
  const bagC = bagLocal(pose, D);

  return (
    <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${facing * s} ${s})`}>
      {props.back?.(j)}
      {/* backpack */}
      {props.bag && (
        <g transform={`translate(${bagC[0]} ${bagC[1]}) rotate(${pose.lean})`}>
          <BagShape color={props.bag} />
        </g>
      )}
      {arm(j.arm2, false)}
      {leg(j.leg2)}
      {leg(j.leg1)}
      {props.skirt && <path d={quad(20, 70, 50, -96)} fill={props.skirt} stroke={ink} strokeWidth={6} strokeLinejoin="round" />}
      <path d={pl([j.hip, j.neck])} {...line} />
      {props.shirt && <path d={quad(kid ? 26 : 30, kid ? 34 : 38, D.torso - 2, 6)} fill={props.shirt} stroke={ink} strokeWidth={6} strokeLinejoin="round" />}
      {props.shorts && <circle cx={j.hip[0]} cy={j.hip[1]} r={17} fill={props.shorts} />}
      {props.apron && <path d={quad(26, 46, D.torso * 0.78, -70)} fill={props.apron} stroke={ink} strokeWidth={5} strokeLinejoin="round" />}
      {props.bag && (
        <path d={pl([add(j.neck, side, -6), add(add(j.hip, up, D.torso * 0.25), side, 6)])} stroke={PALETTE.bagDark} strokeWidth={8} strokeLinecap="round" />
      )}
      {/* head */}
      <g transform={`translate(${j.head[0]} ${j.head[1]}) rotate(${j.headAng})`}>
        {props.hair === 'bun' && (
          <g>
            <circle cx={-R * 0.72} cy={-R * 0.78} r={19} fill={ink} />
            <path d={`M ${-R * 0.9} ${-R * 0.2} Q ${-R * 1.35} ${R * 0.6} ${-R * 1.0} ${R * 1.05}`} stroke={ink} strokeWidth={10} fill="none" strokeLinecap="round" />
          </g>
        )}
        <circle cx={0} cy={0} r={R} fill={PALETTE.paper} stroke={ink} strokeWidth={sw * 0.95} />
        {props.hair === 'bun' && (
          <path d={`M ${-R - 3} 4 A ${R + 3} ${R + 3} 0 0 1 ${R + 3} -2 Q ${R * 0.4} ${-R * 0.62} ${-R * 0.05} ${-R * 0.42} Q ${-R * 0.5} ${-R * 0.05} ${-R - 3} 4 Z`} fill={ink} />
        )}
        {props.hair === 'cowlick' && (
          <g>
            <path
              d={`M ${-R - 3} 10 A ${R + 3} ${R + 3} 0 0 1 ${R * 0.7} ${-R * 0.78} Q ${R * 0.28} ${-R * 0.5} ${-R * 0.12} ${-R * 0.66} Q ${-R * 0.36} ${-R * 0.22} ${-R * 0.7} ${-R * 0.12} Q ${-R * 0.86} ${R * 0.12} ${-R - 3} 10 Z`}
              fill={ink}
            />
            <path d={`M ${-R * 0.1} ${-R * 0.98} q -10 -34 18 -38 q 20 -2 13 16`} stroke={ink} strokeWidth={8} fill="none" strokeLinecap="round" />
            <path d={`M ${-R * 0.35} ${-R * 0.92} q -14 -22 -2 -32`} stroke={ink} strokeWidth={7} fill="none" strokeLinecap="round" />
          </g>
        )}
        {props.hair === 'bald' && (
          <g fill="none" stroke="#9A9A9A" strokeWidth={8} strokeLinecap="round">
            <path d={`M ${-R * 0.98} ${-R * 0.05} q -12 -10 -6 -26`} />
            <path d={`M ${-R * 0.88} ${R * 0.3} q -14 -6 -12 -22`} />
          </g>
        )}
        {props.hat === 'chef' && (
          <g stroke={ink} strokeWidth={5} strokeLinejoin="round">
            <circle cx={-R * 0.42} cy={-R * 1.32} r={R * 0.42} fill="#fff" />
            <circle cx={R * 0.38} cy={-R * 1.36} r={R * 0.44} fill="#fff" />
            <circle cx={0} cy={-R * 1.62} r={R * 0.46} fill="#fff" />
            <rect x={-R * 0.72} y={-R * 1.3} width={R * 1.44} height={R * 0.5} rx={6} fill="#fff" />
            <path d={`M ${-R * 0.56} ${-R * 1.24} L ${-R * 0.56} ${-R * 0.86} M ${R * 0.5} ${-R * 1.24} L ${R * 0.5} ${-R * 0.86}`} stroke="#ddd" strokeWidth={0} />
          </g>
        )}
        <g transform={`scale(${fk})`}>
          <FaceView face={face} big={kid} />
          {props.mustache && (
            <path
              d={`M ${(face.look ?? 14) - 15} 12 q 8 -9 15 -2 q 7 -7 15 2 q -5 7 -15 2 q -10 5 -15 -2 z`}
              fill={ink}
            />
          )}
          {props.glasses && (
            <g fill="none" stroke={ink} strokeWidth={3.5}>
              <circle cx={(face.look ?? 14) - 12} cy={-5} r={10} />
              <circle cx={(face.look ?? 14) + 12} cy={-5} r={10} />
              <path d={`M ${(face.look ?? 14) - 2} -6 L ${(face.look ?? 14) + 2} -6`} />
            </g>
          )}
        </g>
        {props.overHead?.(j)}
      </g>
      {arm(j.arm1, true)}
      {props.front?.(j)}
    </g>
  );
};

/** The kid, with his look in one place. */
export const Kid: React.FC<Omit<FigProps, 'kid'> & {noBag?: boolean}> = ({noBag, ...p}) => (
  <Figure kid hair="cowlick" shirt="#FF5A4E" shorts="#2B4C9B" bag={noBag ? null : PALETTE.bag} sw={9} {...p} />
);

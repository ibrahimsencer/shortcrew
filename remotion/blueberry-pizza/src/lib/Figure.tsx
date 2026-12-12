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


// ── Drawing: classic cartoon look (skin, hair, clothes, dark brown outline) ──
export type Eyes = 'open' | 'wide' | 'closed' | 'happy' | 'sleep' | 'side' | 'star' | 'heart' | 'up' | 'squint';
export type Mouth = 'smile' | 'bigSmile' | 'neutral' | 'frown' | 'o' | 'bigO' | 'chew' | 'flat' | 'pout' | 'drool' | 'full';
export type Face = {
  eyes?: Eyes;
  mouth?: Mouth;
  brows?: 'none' | 'raised' | 'focus' | 'worried' | 'skeptic';
  look?: number; // feature shift: 0 front, 14 three-quarter
  lips?: string; // mouth tint (blueberry!)
  blush?: number; // 0..1
};

const ink = PALETTE.ink;
const MOUTH_IN = '#8C2F39';
const TONGUE = '#F47C8A';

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
  const st = {stroke: ink, strokeWidth: 3.6, fill: 'none', strokeLinecap: 'round' as const};
  const rx = big ? 6.6 : 5.2;
  const ry = big ? 8.4 : 6.4;
  const white = (k = 1) => <ellipse cx={x} cy={-6} rx={rx * k} ry={ry * k} fill="#fff" stroke={ink} strokeWidth={2.4} />;
  const pupil = (dx: number, dy: number, k = 1) => (
    <g>
      <circle cx={x + dx} cy={-6 + dy} r={(big ? 4.4 : 3.4) * k} fill="#3A2418" />
      <circle cx={x + dx - 1.3} cy={-7.6 + dy} r={big ? 1.7 : 1.3} fill="#fff" />
    </g>
  );
  switch (kind) {
    case 'wide':
      return (
        <g>
          {white(1.22)}
          {pupil(0.8, 0, 0.8)}
        </g>
      );
    case 'closed':
      return <path d={`M ${x - 7} -5 Q ${x} 1 ${x + 7} -5`} {...st} />;
    case 'happy':
      return <path d={`M ${x - 7} -3 Q ${x} -12 ${x + 7} -3`} {...st} />;
    case 'squint':
      return <path d={`M ${x - 7} -9 L ${x + 4} -5.5 L ${x - 7} -2`} {...st} />;
    case 'sleep':
      return <path d={`M ${x - 7} -5 L ${x + 7} -5`} {...st} />;
    case 'side':
      return (
        <g>
          {white()}
          {pupil(2.4, 0.5)}
        </g>
      );
    case 'up':
      return (
        <g>
          {white()}
          {pupil(0.8, -2.8)}
        </g>
      );
    case 'star':
      return <Star x={x} y={-6} r={10.5} fill={PALETTE.gold} />;
    case 'heart':
      return <Heart x={x} y={-6} r={7.5} />;
    default:
      return (
        <g>
          {white()}
          {pupil(1.2, 0.5)}
        </g>
      );
  }
};

const MouthShape: React.FC<{x: number; kind: Mouth; lips?: string}> = ({x, kind, lips}) => {
  const c = lips ?? ink;
  const fillIn = lips ?? MOUTH_IN;
  const st = {stroke: c, strokeWidth: 3.6, fill: 'none', strokeLinecap: 'round' as const};
  const y = 18;
  switch (kind) {
    case 'bigSmile':
      return (
        <g>
          <path d={`M ${x - 12} ${y - 3} Q ${x} ${y + 16} ${x + 12} ${y - 3} Z`} fill={fillIn} stroke={ink} strokeWidth={2.6} strokeLinejoin="round" />
          <path d={`M ${x - 6} ${y + 6} Q ${x} ${y + 1} ${x + 6} ${y + 6} Q ${x} ${y + 10} ${x - 6} ${y + 6} Z`} fill={TONGUE} />
          <path d={`M ${x - 9} ${y - 2.2} L ${x + 9} ${y - 2.2}`} stroke="#fff" strokeWidth={3} strokeLinecap="round" />
        </g>
      );
    case 'neutral':
      return <path d={`M ${x - 6} ${y} L ${x + 6} ${y}`} {...st} />;
    case 'flat':
      return <path d={`M ${x - 8} ${y + 1} L ${x + 8} ${y - 1}`} {...st} />;
    case 'frown':
      return <path d={`M ${x - 8} ${y + 4} Q ${x} ${y - 3} ${x + 8} ${y + 4}`} {...st} />;
    case 'pout':
      return <path d={`M ${x - 6} ${y + 3} Q ${x - 3} ${y - 3} ${x} ${y + 1} Q ${x + 3} ${y - 3} ${x + 6} ${y + 3}`} {...st} />;
    case 'o':
      return <ellipse cx={x} cy={y + 1} rx={4.5} ry={5.8} fill={fillIn} stroke={ink} strokeWidth={2.2} />;
    case 'bigO':
      return (
        <g>
          <ellipse cx={x} cy={y + 3} rx={8} ry={10.5} fill={fillIn} stroke={ink} strokeWidth={2.6} />
          <ellipse cx={x} cy={y + 8} rx={5} ry={3} fill={TONGUE} />
        </g>
      );
    case 'chew':
      return <path d={`M ${x - 8} ${y} Q ${x - 4} ${y + 4} ${x} ${y} Q ${x + 4} ${y + 4} ${x + 8} ${y}`} {...st} />;
    case 'full':
      return <path d={`M ${x - 7} ${y + 1} Q ${x} ${y + 5} ${x + 7} ${y + 1}`} {...st} />;
    case 'drool':
      return (
        <g>
          <ellipse cx={x} cy={y + 2} rx={7} ry={8} fill={fillIn} stroke={ink} strokeWidth={2.4} />
          <path d={`M ${x + 5} ${y + 8} q 3 10 0 14 q -4 -3 0 -14 z`} fill="#A8E1FF" stroke={ink} strokeWidth={1.8} />
        </g>
      );
    default:
      return <path d={`M ${x - 9} ${y - 2} Q ${x} ${y + 8} ${x + 9} ${y - 2}`} {...st} />;
  }
};

export const FaceView: React.FC<{face: Face; big: boolean; skinDark: string}> = ({face, big, skinDark}) => {
  const L = face.look ?? 14;
  const e1 = L - 11.5;
  const e2 = L + 11.5;
  const eyes = face.eyes ?? 'open';
  const st = {stroke: ink, strokeWidth: 3.4, fill: 'none', strokeLinecap: 'round' as const};
  const b = face.brows ?? 'none';
  const blush = face.blush ?? (big ? 0.55 : 0.25);
  return (
    <g>
      {blush > 0 && (
        <g opacity={blush}>
          <ellipse cx={e1 - 6} cy={8} rx={7} ry={4.2} fill="#FF8A8A" />
          <ellipse cx={e2 + 6} cy={8} rx={7} ry={4.2} fill="#FF8A8A" />
        </g>
      )}
      <Eye x={e1} kind={eyes} big={big} />
      <Eye x={e2} kind={eyes} big={big} />
      {/* nose */}
      <path d={`M ${L + 1} 3 q 5 2 1 7`} stroke={skinDark} strokeWidth={3} fill="none" strokeLinecap="round" />
      {b === 'raised' && (
        <g>
          <path d={`M ${e1 - 6} -22 Q ${e1} -27 ${e1 + 6} -22`} {...st} />
          <path d={`M ${e2 - 6} -22 Q ${e2} -27 ${e2 + 6} -22`} {...st} />
        </g>
      )}
      {b === 'focus' && (
        <g>
          <path d={`M ${e1 - 6} -21 L ${e1 + 6} -18`} {...st} />
          <path d={`M ${e2 - 6} -18 L ${e2 + 6} -21`} {...st} />
        </g>
      )}
      {b === 'worried' && (
        <g>
          <path d={`M ${e1 - 6} -18 L ${e1 + 6} -22`} {...st} />
          <path d={`M ${e2 - 6} -22 L ${e2 + 6} -18`} {...st} />
        </g>
      )}
      {b === 'skeptic' && (
        <g>
          <path d={`M ${e1 - 6} -19 L ${e1 + 6} -19`} {...st} />
          <path d={`M ${e2 - 6} -24 Q ${e2} -30 ${e2 + 7} -25`} {...st} />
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
  skin?: string;
  hair?: 'bun' | 'cowlick' | 'bald' | 'short' | null;
  hairColor?: string;
  hat?: 'chef' | null;
  mustache?: string; // colour
  glasses?: boolean;
  shirt?: string;
  sleeves?: 'short' | 'long';
  shorts?: string; // kid shorts
  pants?: string; // long trousers
  skirt?: string;
  apron?: string;
  shoes?: string;
  bag?: string | null;
  only?: 'arms';
  front?: (j: Joints) => React.ReactNode;
  back?: (j: Joints) => React.ReactNode;
  overHead?: (j: Joints) => React.ReactNode;
};

const pl = (pts: V[]) => 'M ' + pts.map((p) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`).join(' L ');
const mid = (a: V, b: V, k: number): V => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k];
const shade = (hex: string, k: number) => {
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return '#' + c.map((v) => Math.max(0, Math.min(255, Math.round(v * k))).toString(16).padStart(2, '0')).join('');
};

/** a limb segment with an outline: dark stroke under a coloured stroke */
const Seg: React.FC<{pts: V[]; w: number; color: string; o?: number}> = ({pts, w, color, o = 4.5}) => (
  <g strokeLinecap="round" strokeLinejoin="round" fill="none">
    <path d={pl(pts)} stroke={ink} strokeWidth={w + o * 2} />
    <path d={pl(pts)} stroke={color} strokeWidth={w} />
  </g>
);

export const Figure: React.FC<FigProps> = (props) => {
  const {x, y, s = 1.2, facing = 1, rot = 0, pose, face = {}, kid = false} = props;
  const D = kid ? KID : ADULT;
  const j = joints(pose, D);
  const R = D.headR;
  const fk = kid ? 1.42 : 1;
  const skin = props.skin ?? '#F5C6A0';
  const skinDark = shade(skin, 0.82);
  const shirt = props.shirt ?? '#5B8DEF';
  const hairC = props.hairColor ?? '#6B3F24';
  const armW = kid ? 17 : 19;
  const legW = kid ? 20 : 24;
  const up = dir(pose.lean);
  const side = dir(pose.lean + 90);

  const arm = (a: typeof j.arm1) => {
    const long = props.sleeves === 'long';
    return (
      <g>
        <Seg pts={[j.sh, a.el, a.hand]} w={armW} color={long ? shirt : skin} />
        {!long && <Seg pts={[j.sh, mid(j.sh, a.el, 0.55)]} w={armW + 7} color={shirt} o={3.5} />}
        {long && <path d={pl([mid(a.el, a.hand, 0.82), mid(a.el, a.hand, 0.84)])} stroke={shade(shirt, 0.85)} strokeWidth={armW + 2} strokeLinecap="round" />}
        <circle cx={a.hand[0]} cy={a.hand[1]} r={armW * 0.78} fill={skin} stroke={ink} strokeWidth={4} />
      </g>
    );
  };
  const leg = (l: typeof j.leg1) => {
    const pantsC = props.pants;
    const shoe = props.shoes ?? (kid ? '#E8473A' : '#5A3E2B');
    return (
      <g>
        <Seg pts={[j.hip, l.knee, l.foot]} w={legW} color={pantsC ?? skin} />
        {kid && <Seg pts={[mid(l.knee, l.foot, 0.78), l.foot]} w={legW} color="#FFFFFF" o={4} />}
        <g transform={`translate(${(l.foot[0] + l.toe[0]) / 2} ${(l.foot[1] + l.toe[1]) / 2}) rotate(${l.sa - 180})`}>
          <path d={kid ? 'M -18 6 Q -20 -14 2 -12 Q 22 -10 24 4 Q 24 9 18 9 L -14 9 Q -18 9 -18 6 Z' : 'M -16 6 Q -18 -10 2 -10 Q 26 -8 28 4 Q 28 8 22 8 L -12 8 Q -16 8 -16 6 Z'} fill={shoe} stroke={ink} strokeWidth={4.5} strokeLinejoin="round" />
          {kid && <path d="M -17 5 L 23 5" stroke="#fff" strokeWidth={3.5} strokeLinecap="round" />}
        </g>
        {props.shorts && <Seg pts={[j.hip, mid(j.hip, l.knee, 0.62)]} w={legW + 8} color={props.shorts} o={4} />}
      </g>
    );
  };
  const quad = (tw: number, bw: number, topUp: number, botUp: number) => {
    const t = add(j.hip, up, topUp);
    const b = add(j.hip, up, botUp);
    const p = [add(t, side, -tw), add(t, side, tw), add(b, side, bw), add(b, side, -bw)];
    return `M ${p[0][0]} ${p[0][1]} L ${p[1][0]} ${p[1][1]} L ${p[2][0]} ${p[2][1]} L ${p[3][0]} ${p[3][1]} Z`;
  };
  const bagC = bagLocal(pose, D);

  if (props.only === 'arms')
    return (
      <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${facing * s} ${s})`}>
        {arm(j.arm2)}
        {arm(j.arm1)}
      </g>
    );

  return (
    <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${facing * s} ${s})`}>
      {props.back?.(j)}
      {props.bag && (
        <g transform={`translate(${bagC[0]} ${bagC[1]}) rotate(${pose.lean})`}>
          <BagShape color={props.bag} />
        </g>
      )}
      {arm(j.arm2)}
      {leg(j.leg2)}
      {leg(j.leg1)}
      {props.skirt && <path d={quad(kid ? 26 : 30, kid ? 50 : 66, 40, -95)} fill={props.skirt} stroke={ink} strokeWidth={5} strokeLinejoin="round" />}
      {/* neck */}
      <Seg pts={[add(j.neck, up, -4), add(j.neck, up, D.neck + 8)]} w={kid ? 16 : 16} color={skin} o={4} />
      {/* torso */}
      <path d={quad(kid ? 25 : 28, kid ? 29 : 32, D.torso + 2, props.pants || props.shorts ? 4 : -2)} fill={shirt} stroke={ink} strokeWidth={9} strokeLinejoin="round" />
      <path d={quad(kid ? 25 : 28, kid ? 29 : 32, D.torso + 2, props.pants || props.shorts ? 4 : -2)} fill={shirt} />
      {props.shorts && <path d={quad(kid ? 29 : 32, kid ? 30 : 33, 14, -6)} fill={props.shorts} stroke={ink} strokeWidth={4.5} strokeLinejoin="round" />}
      {props.pants && <path d={quad(32, 33, 12, -6)} fill={props.pants} stroke={ink} strokeWidth={4.5} strokeLinejoin="round" />}
      {/* collar */}
      <path d={pl([add(add(j.neck, up, 2), side, -10), add(add(j.neck, up, -8), side, 2), add(add(j.neck, up, 2), side, 12)])} stroke={shade(shirt, 0.75)} strokeWidth={4} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      {props.apron && <path d={quad(22, 40, D.torso * 0.72, -60)} fill={props.apron} stroke={ink} strokeWidth={4.5} strokeLinejoin="round" />}
      {props.bag && <Seg pts={[add(j.neck, side, -8), add(add(j.hip, up, D.torso * 0.3), side, 4)]} w={7} color={PALETTE.bagDark} o={3} />}
      {/* head */}
      <g transform={`translate(${j.head[0]} ${j.head[1]}) rotate(${j.headAng})`}>
        {props.hair === 'bun' && (
          <g>
            <circle cx={-R * 0.74} cy={-R * 0.8} r={R * 0.42} fill={hairC} stroke={ink} strokeWidth={5} />
            <circle cx={-R * 0.62} cy={-R * 0.62} r={R * 0.1} fill="#E8735A" stroke={ink} strokeWidth={3} />
          </g>
        )}
        <circle cx={0} cy={0} r={R} fill={skin} stroke={ink} strokeWidth={kid ? 6.5 : 5.5} />
        {props.hair === 'bun' && (
          <path d={`M ${-R - 3} 8 A ${R + 3} ${R + 3} 0 0 1 ${R + 2} -6 Q ${R * 0.45} ${-R * 0.6} ${R * 0.02} ${-R * 0.42} Q ${-R * 0.42} ${-R * 0.1} ${-R * 0.62} ${R * 0.35} Q ${-R * 0.9} ${R * 0.4} ${-R - 3} 8 Z`} fill={hairC} stroke={ink} strokeWidth={5} strokeLinejoin="round" />
        )}
        {props.hair === 'cowlick' && (
          <g stroke={ink} strokeLinejoin="round" strokeLinecap="round">
            <path d={`M ${R * 0.02} ${-R * 0.96} q -16 -30 8 -42 q 22 -8 22 12`} fill="none" strokeWidth={14} />
            <path d={`M ${R * 0.02} ${-R * 0.96} q -16 -30 8 -42 q 22 -8 22 12`} fill="none" stroke={hairC} strokeWidth={6} />
            <path
              d={`M ${-R - 3} 14 A ${R + 3} ${R + 3} 0 0 1 ${R * 0.78} ${-R * 0.7} Q ${R * 0.52} ${-R * 0.46} ${R * 0.28} ${-R * 0.58} Q ${R * 0.1} ${-R * 0.36} ${-R * 0.12} ${-R * 0.52} Q ${-R * 0.3} ${-R * 0.18} ${-R * 0.52} ${-R * 0.26} Q ${-R * 0.62} ${R * 0.2} ${-R * 0.86} ${R * 0.34} Q ${-R * 0.98} ${R * 0.3} ${-R - 3} 14 Z`}
              fill={hairC}
              strokeWidth={5.5}
            />
          </g>
        )}
        {props.hair === 'short' && (
          <path d={`M ${-R - 2} 6 A ${R + 2} ${R + 2} 0 0 1 ${R * 0.8} ${-R * 0.62} Q ${R * 0.2} ${-R * 0.5} ${-R * 0.4} ${-R * 0.3} Q ${-R * 0.7} ${R * 0.1} ${-R - 2} 6 Z`} fill={hairC} stroke={ink} strokeWidth={5} strokeLinejoin="round" />
        )}
        {props.hair === 'bald' && (
          <g stroke={ink} strokeWidth={4.5} strokeLinejoin="round">
            <path d={`M ${-R * 1.02} ${-R * 0.25} Q ${-R * 1.3} ${R * 0.1} ${-R * 0.95} ${R * 0.42} Q ${-R * 0.7} ${R * 0.2} ${-R * 0.72} ${-R * 0.1} Z`} fill={hairC} />
            <path d={`M ${R * 0.62} ${-R * 0.62} q 10 -6 14 4`} fill="none" stroke={hairC} strokeWidth={4} strokeLinecap="round" />
          </g>
        )}
        {/* ear */}
        {props.hair !== 'bun' && (
          <g>
            <ellipse cx={-R * 0.4} cy={R * 0.1} rx={R * 0.16} ry={R * 0.21} fill={skin} stroke={ink} strokeWidth={4} />
            <path d={`M ${-R * 0.36} ${R * 0.02} q -6 6 0 14`} stroke={skinDark} strokeWidth={3} fill="none" strokeLinecap="round" />
          </g>
        )}
        {props.hat === 'chef' && (
          <g stroke={ink} strokeWidth={5} strokeLinejoin="round">
            <circle cx={-R * 0.42} cy={-R * 1.32} r={R * 0.42} fill="#fff" />
            <circle cx={R * 0.38} cy={-R * 1.36} r={R * 0.44} fill="#fff" />
            <circle cx={0} cy={-R * 1.62} r={R * 0.46} fill="#fff" />
            <rect x={-R * 0.72} y={-R * 1.3} width={R * 1.44} height={R * 0.52} rx={6} fill="#fff" />
            <path d={`M ${-R * 0.3} ${-R * 1.22} L ${-R * 0.3} ${-R * 0.88} M ${R * 0.3} ${-R * 1.22} L ${R * 0.3} ${-R * 0.88}`} stroke="#DDD" strokeWidth={3} />
          </g>
        )}
        <g transform={`scale(${fk})`}>
          <FaceView face={face} big={kid} skinDark={skinDark} />
          {props.mustache && <path d={`M ${(face.look ?? 14) - 14} 13 q 7 -8 14 -2 q 7 -6 14 2 q -5 7 -14 2 q -9 5 -14 -2 z`} fill={props.mustache} stroke={ink} strokeWidth={2.4} strokeLinejoin="round" />}
          {props.glasses && (
            <g fill="rgba(255,255,255,0.25)" stroke={ink} strokeWidth={3}>
              <circle cx={(face.look ?? 14) - 11.5} cy={-5} r={9.5} />
              <circle cx={(face.look ?? 14) + 11.5} cy={-5} r={9.5} />
              <path d={`M ${(face.look ?? 14) - 2} -6 L ${(face.look ?? 14) + 2} -6`} />
            </g>
          )}
        </g>
        {props.overHead?.(j)}
      </g>
      {arm(j.arm1)}
      {props.front?.(j)}
    </g>
  );
};

/** The kid, with his look in one place. */
export const Kid: React.FC<Omit<FigProps, 'kid'> & {noBag?: boolean}> = ({noBag, ...p}) => (
  <Figure kid skin="#F7CBA6" hair="cowlick" hairColor="#7A4526" shirt="#EF5A3C" shorts="#3768B8" shoes="#2F6FD6" bag={noBag ? null : PALETTE.bag} {...p} />
);

/** The cast's looks. */
export const GRANDPA = {skin: '#F2C8A8', hair: 'bald' as const, hairColor: '#E6E6E6', glasses: true, mustache: '#F2F2F2', shirt: '#7E9BD1', sleeves: 'long' as const, pants: '#8A6E57', shoes: '#5A3E2B'};
export const CHEF = {skin: '#E0A57E', hair: 'short' as const, hairColor: '#2E2420', hat: 'chef' as const, mustache: '#2E2420', shirt: '#FFFFFF', sleeves: 'long' as const, apron: '#F3F3F3', pants: '#444444'};
export const MOM = {skin: '#EDBE97', hair: 'bun' as const, hairColor: '#5A3320', shirt: '#2FA192', sleeves: 'long' as const, skirt: '#E8735A', shoes: '#8E3B46'};

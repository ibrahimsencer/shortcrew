import React from 'react';
import {AbsoluteFill} from 'remotion';
import {IconKind, PALETTE, PIECES, SCENES} from '../config';
import {clamp, easeInOut, lerp, prog, sp, useSceneTime} from '../lib/anim';
import {Captions} from '../lib/Caption';
import {BagShape, Kid, mixPose, Pose, POSE, runPose} from '../lib/Figure';
import {Pizza, Steam} from '../lib/Pizza';
import {assembledPos, Piece} from '../lib/Puzzle';
import {Canvas, Sparkle, Window} from '../lib/Sets';

const SC = SCENES.night;
const B = SC.beats;
const ink = PALETTE.ink;

export const FLOAT: Record<IconKind, [number, number]> = {
  dog: [170, 560],
  honey: [420, 610],
  bus: [660, 540],
  kite: [900, 600],
  ball: [250, 800],
  cloud: [530, 830],
  boat: [780, 790],
  flower: [950, 860],
  cat: [150, 1030],
  bird: [400, 1020],
  butterfly: [650, 1040],
  dough: [890, 1060],
  blueberry: [560, 1240],
  snail: [870, 1270],
};
const ORDER = Object.keys(FLOAT) as IconKind[];
const NEED: IconKind[] = ['honey', 'dough', 'blueberry', 'cloud'];
const TRIES: {a: IconKind; b: IconKind; at: number}[] = [
  {a: 'dog', b: 'bus', at: 2.1},
  {a: 'ball', b: 'kite', at: 2.95},
  {a: 'bird', b: 'flower', at: 3.8},
];
const CENTER: [number, number] = [540, 830];
const S_BIG = 200;
const S_SMALL = 120;
const BAG: [number, number] = [580, 1500];
const KX = 300;
const HIP = 1535;
const FLOOR_SIT: Pose = {lean: 6, head: 2, a1: 34, e1: 40, a2: 24, e2: 40, l1: 82, k1: 16, l2: 76, k2: 26};

const Cross: React.FC<{x: number; y: number; s: number}> = ({x, y, s}) =>
  s <= 0 ? null : (
    <g transform={`translate(${x} ${y}) scale(${s})`} strokeLinecap="round">
      <path d="M -30 -30 L 30 30 M 30 -30 L -30 30" stroke={ink} strokeWidth={22} />
      <path d="M -30 -30 L 30 30 M 30 -30 L -30 30" stroke="#FF4D4D" strokeWidth={12} />
    </g>
  );

/** where a floating piece is at time t (before the glow) */
const floatPos = (id: IconKind, t: number): [number, number, number] => {
  const k = ORDER.indexOf(id);
  const out = sp(t, B.dump + k * 0.035, {damping: 13, stiffness: 90});
  const [fx, fy] = FLOAT[id];
  const bob = Math.sin(t * 1.6 + k * 1.3) * 10 * out;
  let x = lerp(BAG[0], fx, out);
  let y = lerp(BAG[1] - 60, fy, out) - Math.sin(clamp(out) * Math.PI) * 120 + bob;
  let rot = Math.sin(t * 1.1 + k) * 9 + (1 - out) * 200;
  // failed pairs
  for (const tr of TRIES) {
    if (id !== tr.a && id !== tr.b) continue;
    const other = id === tr.a ? tr.b : tr.a;
    const [ox, oy] = FLOAT[other];
    const mx = (fx + ox) / 2;
    const my = (fy + oy) / 2;
    const dx = fx - mx;
    const dy = fy - my;
    const L = Math.hypot(dx, dy);
    const touch = 80 / L; // stop when the edges meet
    const go = easeInOut(clamp((t - (tr.at - 0.3)) / 0.3));
    const back = clamp((t - tr.at) / 0.45);
    const f = t < tr.at ? go * (1 - touch) : (1 - touch) * (1 - easeInOut(back));
    x -= dx * f;
    y -= dy * f;
    if (t > tr.at && t < tr.at + 0.45) rot += Math.sin((t - tr.at) * 40) * 12 * (1 - back);
  }
  return [x, y, rot];
};

export const S4Night: React.FC = () => {
  const t = useSceneTime();
  const bagOpen = prog(t, B.unzip, B.unzip + 0.3);
  const sitUp = prog(t, B.glow - 0.2, B.glow + 0.3);
  const giveUp = prog(t, B.giveUp, B.giveUp + 0.4) * (1 - sitUp);
  const jumpT = prog(t, B.jump, B.jump + 0.3);
  const runT = prog(t, B.jump + 0.3, SC.end - SC.start, (v) => v);
  let pose: Pose = mixPose(FLOOR_SIT, {...POSE.lean_back}, giveUp);
  const lookDy = TRIES.some((tr) => t > tr.at - 0.3 && t < tr.at + 0.5);
  if (t > B.imagine) pose = mixPose(pose, {...FLOOR_SIT, lean: 10, head: -16, a1: 70, e1: 80, a2: 60, e2: 80}, prog(t, B.imagine, B.imagine + 0.5));
  if (t > B.jump) pose = t < B.jump + 0.3 ? mixPose(pose, POSE.cheer, jumpT) : runPose(t * 16);
  const hipY = t < B.jump ? HIP : t < B.jump + 0.3 ? lerp(HIP, 1330, Math.sin(jumpT * Math.PI * 0.5)) : 1375 - Math.abs(Math.sin(t * 16)) * 16;
  const kx = lerp(KX, 1300, runT);
  const failFace = TRIES.some((tr) => t > tr.at && t < tr.at + 0.6);
  const face =
    t > B.jump
      ? {eyes: 'happy' as const, mouth: 'bigSmile' as const}
      : t > B.imagine + 0.2
        ? {eyes: 'star' as const, mouth: (t > B.imagine + 1.0 ? 'drool' : 'bigO') as any, blush: 1}
        : t > B.glow - 0.2
          ? {eyes: 'wide' as const, mouth: (t > B.click ? 'bigSmile' : 'o') as any}
          : t > B.giveUp
            ? {eyes: 'closed' as const, mouth: 'flat' as const, brows: 'worried' as const}
            : failFace
              ? {eyes: 'squint' as const, mouth: 'frown' as const}
              : lookDy
                ? {eyes: 'up' as const, mouth: 'o' as const}
                : {eyes: (t > B.dump ? 'wide' : 'open') as any, mouth: (t > B.dump ? 'bigO' : 'smile') as any};

  // glow / assemble
  const dimOthers = prog(t, B.glow, B.glow + 0.8);
  const gather = (id: IconKind) => {
    const k = NEED.indexOf(id);
    const g = prog(t, B.glow + k * 0.3, B.glow + k * 0.3 + 0.3);
    return g;
  };
  const moveIn = prog(t, 6.6, 7.7);
  const gap = t < 7.7 ? lerp(90, 16, moveIn) : t < B.click - 0.03 ? 16 : lerp(16, 0, clamp((t - (B.click - 0.03)) / 0.03));
  const clicked = t >= B.click;
  const reveal = prog(t, B.click, B.click + 0.35);
  const seam = 1 - prog(t, B.imagine, B.imagine + 0.6);
  const scatter = prog(t, B.click, B.click + 0.9);
  const dream = prog(t, B.imagine + 0.3, B.imagine + 0.9) * (1 - prog(t, B.jump + 0.2, B.jump + 0.8));
  const shake = t > B.click && t < B.click + 0.22 ? Math.sin(t * 120) * 10 * (1 - (t - B.click) / 0.22) : 0;
  const ring = prog(t, B.click, B.click + 0.6, (v) => v);

  return (
    <>
      <AbsoluteFill style={{transform: `translate(${shake}px, ${shake * 0.6}px)`}}>
        <Canvas bg="#26305C">
          <rect x={0} y={0} width={1080} height={1600} fill="#26305C" />
          <Window x={70} y={430} w={300} h={330} top="#0E1230" bottom="#26306A" id="w4" frame="#D8D2F0">
            <circle cx={280} cy={530} r={46} fill="#FFF3C4" />
            {[[120, 500], [190, 640], [330, 700], [140, 720]].map(([x, y], k) => (
              <circle key={k} cx={x} cy={y} r={4} fill="#fff" opacity={0.5 + 0.5 * Math.sin(t * 3 + k)} />
            ))}
          </Window>
          {/* bed */}
          <g stroke={ink} strokeWidth={6} strokeLinejoin="round">
            <rect x={760} y={1180} width={40} height={400} rx={10} fill="#8B6BC8" />
            <rect x={780} y={1360} width={340} height={200} rx={20} fill="#B9A6F0" />
            <rect x={800} y={1310} width={150} height={70} rx={30} fill="#fff" />
          </g>
          <rect x={0} y={1580} width={1080} height={340} fill="#3A3F6E" />
          <path d="M 0 1580 L 1080 1580" stroke={ink} strokeWidth={6} />
          <ellipse cx={540} cy={1600} rx={420} ry={60} fill="#5A5F9E" opacity={0.5} />
          {/* dream glow behind the pieces */}
          <circle cx={CENTER[0]} cy={CENTER[1]} r={420} fill="#FFD36B" opacity={0.18 * Math.max(prog(t, B.glow, B.click), dream)} filter="url(#bigBlur)" />
          {/* bag */}
          <g transform={`translate(${BAG[0]} ${BAG[1]}) scale(1.6)`}>
            <BagShape open={bagOpen} />
          </g>
          {/* the kid */}
          <Kid x={kx} y={hipY} s={1.45} pose={pose} face={face} noBag />
          {/* thought bubble trail */}
          {dream > 0 &&
            [[380, 1130, 14], [420, 1080, 20], [470, 1020, 28]].map(([x, y, r], k) => (
              <circle key={k} cx={x} cy={y} r={r * dream} fill="#fff" stroke={ink} strokeWidth={4} opacity={0.9} />
            ))}
          {/* floating pieces */}
          {ORDER.map((id) => {
            const need = PIECES[id].need;
            const out = t - B.dump;
            if (out < 0) return null;
            let [x, y, rot] = floatPos(id, t);
            let S = S_SMALL;
            let scale = clamp(out / 0.25);
            let opacity = 1;
            let glow = 0;
            let dim = 0;
            if (need) {
              glow = gather(id) * (1 - prog(t, B.click + 0.2, B.click + 1.0));
              const [ax, ay] = assembledPos(id, CENTER[0], CENTER[1], S_BIG);
              const g = PIECES[id].grid!;
              const ox = (g[1] - 0.5) * 2 * gap;
              const oy = (g[0] - 0.5) * 2 * gap;
              const m = easeInOut(moveIn);
              x = lerp(x, ax + ox, m);
              y = lerp(y, ay + oy, m);
              rot = lerp(rot, 0, m);
              S = S_BIG;
              scale *= lerp(S_SMALL / S_BIG, 1, m);
              if (clicked) {
                x = ax;
                y = ay;
              }
              opacity = 1 - prog(t, B.imagine + 0.2, B.imagine + 0.7);
            } else {
              dim = dimOthers;
              const dx = x - CENTER[0];
              const dy = y - CENTER[1];
              x += dx * scatter * 1.4;
              y += dy * scatter * 1.4;
              opacity = 1 - scatter;
              rot += scatter * 120;
            }
            return <Piece key={id} id={id} x={x} y={y} S={S} rot={rot} scale={scale} opacity={opacity} glow={glow} dim={dim} reveal={need ? reveal : 0} seam={need ? seam : 1} t={t} />;
          })}
          {TRIES.map((tr) => {
            const [ax, ay] = FLOAT[tr.a];
            const [bx, by] = FLOAT[tr.b];
            const u = t - tr.at;
            return <Cross key={tr.a} x={(ax + bx) / 2} y={(ay + by) / 2 - 10} s={u > 0 && u < 0.6 ? sp(t, tr.at, {damping: 9, stiffness: 260}) * (1 - clamp((u - 0.45) / 0.15)) : 0} />;
          })}
          {/* click ring */}
          {clicked && ring < 1 && <circle cx={CENTER[0]} cy={CENTER[1]} r={200 + ring * 500} fill="none" stroke="#FFF3B8" strokeWidth={30 * (1 - ring)} opacity={1 - ring} />}
          {/* the dream pizza */}
          {dream > 0 && (
            <g transform={`translate(${CENTER[0]} ${CENTER[1] + Math.sin(t * 2) * 12}) scale(${lerp(1, 1.18, prog(t, B.imagine, B.imagine + 2))}) rotate(${(t - B.imagine) * 6})`} opacity={dream}>
              <circle r={300} fill="#fff" opacity={0.12} />
              <Pizza r={S_BIG * 0.86} stage={{}} id="dream" />
              <g transform="translate(0 -190)">
                <Steam t={t} w={200} />
              </g>
            </g>
          )}
          {dream > 0 &&
            [0, 1, 2, 3, 4, 5].map((k) => {
              const a = t * 0.8 + (k * Math.PI) / 3;
              return <Sparkle key={k} x={CENTER[0] + Math.cos(a) * 330} y={CENTER[1] + Math.sin(a) * 300} r={26 * dream * (0.6 + 0.4 * Math.sin(t * 5 + k))} />;
            })}
        </Canvas>
      </AbsoluteFill>
      <AbsoluteFill style={{background: '#FFF8E0', opacity: clicked ? 0.55 * (1 - prog(t, B.click, B.click + 0.25, (v) => v)) : 0}} />
      <Captions caps={SC.captions} t={t} end={SC.end - SC.start} dark />
    </>
  );
};

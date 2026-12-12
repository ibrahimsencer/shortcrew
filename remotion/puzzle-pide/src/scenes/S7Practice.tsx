import React from 'react';
import {PALETTE, SCENES} from '../config';
import {clamp, easeInOut, lerp, prog, sp, useSceneTime} from '../lib/anim';
import {HourglassIcon, Pepper, ThermoIcon, Tomato} from '../lib/Icons';
import {PideArt} from '../lib/PideArt';
import {Piece} from '../lib/Puzzle';
import {Bowl, Canvas, Heart, KITCHEN, KitchenBack, KitchenFront} from '../lib/Sets';
import {Face, joints, mixPose, Pose, POSE, StickFigure, walkBob, walkPose, worldOf} from '../lib/StickFigure';
import {Dough, FlourPuff, kneadCycle} from './S2Mother';

const SC = SCENES.practice;
const B = SC.beats;
const ink = PALETTE.ink;
const S = 1.2;

const KNEAD_UP: Pose = {lean: 8, head: 12, a1: 50, e1: 40, a2: 46, e2: 42, l1: 4, k1: 0, l2: -4, k2: 0};
const KNEAD_DN: Pose = {lean: 16, head: 14, a1: 64, e1: 20, a2: 60, e2: 22, l1: 4, k1: 0, l2: -4, k2: 0};
const CHOP_UP: Pose = {lean: 10, head: 16, a1: 70, e1: 50, a2: 50, e2: 30, l1: 4, k1: 0, l2: -4, k2: 0};
const CHOP_DN: Pose = {lean: 12, head: 18, a1: 62, e1: 14, a2: 50, e2: 30, l1: 4, k1: 0, l2: -4, k2: 0};
const PUSH: Pose = {lean: 14, head: 10, a1: 70, e1: 10, a2: 64, e2: 12, l1: 4, k1: 0, l2: -4, k2: 0};
const OVEN: Pose = {lean: 6, head: -4, a1: 96, e1: 4, a2: 90, e2: 6, l1: 4, k1: 0, l2: -4, k2: 0};
const CARRY: Pose = {lean: 2, head: 6, a1: 70, e1: 22, a2: 64, e2: 24, l1: 4, k1: 0, l2: -4, k2: 0};
const EAT: Pose = {lean: 2, head: -4, a1: 50, e1: 140, a2: -6, e2: 10, l1: 4, k1: 0, l2: -4, k2: 0};
const SURPRISE: Pose = {lean: -4, head: -6, a1: 120, e1: 40, a2: 110, e2: 40, l1: 6, k1: 0, l2: -6, k2: 0};

const Badge: React.FC<{x: number; y: number; t: number; at: number; until: number; children: React.ReactNode}> = ({x, y, t, at, until, children}) => {
  if (t < at || t > until) return null;
  const s = sp(t, at, {damping: 11, stiffness: 160}) * (1 - prog(t, until - 0.3, until));
  return (
    <g transform={`translate(${x} ${y + Math.sin(t * 3) * 6}) scale(${s})`}>
      <circle r={58} fill="#FFFFFF" stroke={ink} strokeWidth={5} />
      {children}
    </g>
  );
};

export const S7Practice: React.FC = () => {
  const t = useSceneTime();
  const top = KITCHEN.counterTop;
  const hipY = 1254;

  // ── the man's path ──
  let manX = 470;
  let facing: 1 | -1 = 1;
  let pose: Pose = POSE.relaxed;
  let bob = 0;
  let face: Face = {eyes: 'open', mouth: 'smile'};

  const walk = (x0: number, x1: number, a: number, b: number) => {
    const k = prog(t, a, b, easeInOut);
    const x = lerp(x0, x1, k);
    const ph = Math.abs(x - x0) / 48;
    const amp = Math.min(1, (t - a) / 0.2, (b - t) / 0.2);
    return {x, pose: walkPose(ph, clamp(amp)), bob: walkBob(ph, clamp(amp))};
  };

  const kn = kneadCycle(t, B.knead[0], B.knead[1], 0.4);
  if (t < B.walkIn[1]) {
    const w = walk(-120, 470, B.walkIn[0], B.walkIn[1]);
    manX = w.x;
    pose = w.pose;
    bob = w.bob;
  } else if (t < B.knead[1]) {
    pose = mixPose(POSE.relaxed, mixPose(KNEAD_UP, KNEAD_DN, kn.c), kn.on);
    face = {eyes: 'open', mouth: 'smile', brows: 'focus'};
  } else if (t < B.chop[1]) {
    const c = (1 - Math.cos(((t - B.chop[0] - 0.25) / 0.3) * Math.PI * 2)) / 2;
    const on = Math.min(clamp((t - B.chop[0]) / 0.2), clamp((B.chop[1] - t) / 0.2));
    pose = mixPose(POSE.relaxed, mixPose(CHOP_DN, CHOP_UP, c), on);
    face = {eyes: 'open', mouth: 'smile', brows: 'focus'};
  } else if (t < B.rest[0] + 0.35) {
    // slide the bowl into the sunny corner
    pose = mixPose(POSE.relaxed, PUSH, Math.sin(prog(t, B.rest[0], B.rest[0] + 0.35) * Math.PI));
  } else if (t < B.rest[0] + 0.85) {
    const w = walk(470, 720, B.rest[0] + 0.35, B.rest[0] + 0.85);
    manX = w.x;
    pose = w.pose;
    bob = w.bob;
  } else if (t < B.oven[0]) {
    manX = 720;
    facing = -1;
    pose = mixPose(POSE.relaxed, POSE.wait, sp(t, B.rest[0] + 0.85, {damping: 18}));
    face = t > B.rest[0] + 1.3 ? {eyes: 'closed', mouth: 'smile'} : {eyes: 'open', mouth: 'smile'};
  } else if (t < B.oven[1]) {
    manX = 720;
    const open = sp(t, B.oven[0], {damping: 16});
    const carry = sp(t, B.oven[0] + 1.25, {damping: 16});
    pose = mixPose(mixPose(POSE.relaxed, OVEN, open), CARRY, carry);
    facing = t < B.oven[0] + 1.25 ? 1 : -1;
    face = {eyes: 'open', mouth: 'bigSmile'};
  } else {
    // walk toward mum, set the pide down, eat together
    const w = walk(720, 650, B.mom[0] + 0.5, B.mom[0] + 1.1);
    manX = w.x;
    facing = -1;
    const eat = sp(t, B.mom[0] + 1.35, {damping: 15});
    pose = t < B.mom[0] + 1.1 && t > B.mom[0] + 0.5 ? mixPose(w.pose, CARRY, 0.7) : mixPose(CARRY, EAT, eat);
    bob = t < B.mom[0] + 1.1 ? w.bob : 0;
    face = eat > 0.5 ? {eyes: 'happy', mouth: Math.sin(t * 14) > 0 ? 'chew' : 'smile'} : {eyes: 'open', mouth: 'bigSmile'};
  }

  // ── mum ──
  const momIn = prog(t, B.mom[0], B.mom[0] + 0.8, easeInOut);
  const momX = lerp(-140, 280, momIn);
  const momPh = (momX + 140) / 46;
  const momWalking = t > B.mom[0] && t < B.mom[0] + 0.8;
  const surprised = t >= B.mom[0] + 0.8 && t < B.mom[0] + 1.25;
  let momPose: Pose = momWalking ? walkPose(momPh) : POSE.relaxed;
  if (t >= B.mom[0] + 0.8) momPose = mixPose(POSE.relaxed, SURPRISE, Math.sin(prog(t, B.mom[0] + 0.8, B.mom[0] + 1.35) * Math.PI));
  if (t >= B.mom[0] + 1.35) momPose = mixPose(POSE.relaxed, EAT, sp(t, B.mom[0] + 1.4, {damping: 15}));
  const momFace: Face = surprised
    ? {eyes: 'wide', mouth: 'o', brows: 'raised'}
    : t >= B.mom[0] + 1.35
      ? {eyes: 'happy', mouth: Math.sin(t * 14 + 1) > 0 ? 'chew' : 'bigSmile', blush: true}
      : {eyes: 'open', mouth: 'smile'};

  // ── props ──
  const j = joints(pose);
  const h1 = worldOf(j.arm1.hand, manX, hipY + bob, S, facing);
  const h2 = worldOf(j.arm2.hand, manX, hipY + bob, S, facing);
  const bowlX = t < B.rest[0] ? 545 : lerp(545, 455, prog(t, B.rest[0], B.rest[0] + 0.35));
  const rise = prog(t, B.rest[0] + 0.9, B.rest[1] - 0.2, easeInOut);
  const bowlGone = prog(t, B.oven[0] + 0.4, B.oven[0] + 0.7);
  const chopN = Math.floor(clamp((t - B.chop[0]) / (B.chop[1] - B.chop[0])) * 5);
  const ovenOpen = prog(t, B.oven[0] + 0.15, B.oven[0] + 0.5) * (1 - prog(t, B.oven[0] + 1.3, B.oven[0] + 1.6));
  const ovenGlow = t > B.rest[1] - 0.6 ? 1 : 0.2;
  // pide: inside the oven → in his hands → on the counter
  const inHands = t >= B.oven[0] + 0.6;
  const onCounter = t >= B.mom[0] + 1.2;
  const pideW = 230;
  let pX = KITCHEN.ovenX + KITCHEN.ovenW / 2;
  let pY = KITCHEN.ovenY + 150;
  if (inHands) {
    pX = (h1[0] + h2[0]) / 2 + facing * 30;
    pY = Math.min(h1[1], h2[1]) + 10;
  }
  if (onCounter) {
    pX = 450;
    pY = top - 60;
  }
  const showPide = t >= B.oven[0] + 0.3;
  const momJ = joints(momPose);
  const mh = worldOf(momJ.arm1.hand, momX, hipY, S, 1);

  const Slice: React.FC<{x: number; y: number}> = ({x, y}) => (
    <g transform={`translate(${x} ${y}) rotate(-30)`}>
      <ellipse rx={36} ry={16} fill="#E9A752" stroke={ink} strokeWidth={4} />
      <ellipse rx={24} ry={8} fill="#D9482B" />
      <circle cx={-8} cy={0} r={4} fill="#FF7A5C" />
      <circle cx={8} cy={0} r={3} fill={PALETTE.pepper} />
    </g>
  );

  return (
    <Canvas>
      <KitchenBack sun={1} ovenOpen={ovenOpen} ovenGlow={ovenGlow}>
        {showPide && !inHands && (
          <g transform={`translate(${KITCHEN.ovenX + KITCHEN.ovenW / 2 - 90} ${KITCHEN.ovenY + 164 - 0.6 * 180})`}>
            <PideArt size={180} bg={false} t={t} />
          </g>
        )}
      </KitchenBack>
      {/* mum stands beside the counter (skirt and hair visible) */}
      {t >= B.mom[0] && <StickFigure x={momX} y={hipY + (momWalking ? walkBob(momPh) : 0)} pose={momPose} face={momFace} hair="bun" skirt apron="#F7C6C0" />}
      <StickFigure x={manX} y={hipY + bob} facing={facing} pose={pose} face={face} />
      <KitchenFront />
      {/* knead */}
      {t < B.knead[1] + 0.1 && <Dough x={670} y={top} press={kn.c * kn.on} />}
      {t >= B.knead[0] && t < B.knead[1] && <FlourPuff x={670} y={top - 40} k={((t - B.knead[0]) / 0.4 + 0.5) % 1 * 1.6} />}
      {/* bowl with the dough: rests in the warm corner and rises */}
      {t >= B.knead[1] && bowlGone < 1 && (
        <g opacity={1 - bowlGone}>
          <Bowl x={bowlX} y={top} rise={rise} s={1} />
        </g>
      )}
      {/* chopping board */}
      {t >= B.knead[1] - 0.1 && t < B.oven[0] + 0.5 && (
        <g opacity={1 - prog(t, B.oven[0], B.oven[0] + 0.5)}>
          <rect x={630} y={top - 18} width={190} height={20} rx={8} fill="#E8C38E" stroke={ink} strokeWidth={5} />
          <Tomato x={690} y={top - 40} r={22} />
          <Pepper x={770} y={top - 32} s={0.6} />
          {Array.from({length: chopN}).map((_, k) => (
            <rect key={k} x={644 + k * 18} y={top - 30} width={10} height={12} rx={3} fill={k % 2 ? PALETTE.pepper : PALETTE.tomato} stroke={ink} strokeWidth={2} />
          ))}
        </g>
      )}
      {/* knife in the front hand while chopping */}
      {t >= B.chop[0] && t < B.chop[1] && (
        <g transform={`translate(${h1[0]} ${h1[1]}) rotate(${facing === 1 ? 70 : -70})`}>
          <rect x={-6} y={-30} width={12} height={34} rx={4} fill="#6B4A2B" stroke={ink} strokeWidth={3} />
          <path d="M -7 4 L 7 4 L 5 64 Q 0 72 -7 60 Z" fill="#D9DEE3" stroke={ink} strokeWidth={3} />
        </g>
      )}
      {/* pide in his hands, steaming */}
      {showPide && inHands && !onCounter && (
        <g transform={`translate(${pX - pideW / 2} ${pY - pideW * 0.62})`}>
          <PideArt size={pideW} bg={false} t={t} />
        </g>
      )}
      {onCounter && (
        <g transform={`translate(${pX - 110} ${top - 0.86 * 220})`}>
          <PideArt size={220} bg={false} t={t} />
        </g>
      )}
      {/* steam */}
      {showPide &&
        [0, 1, 2].map((k) => {
          const ph = (t * 0.7 + k / 3) % 1;
          return (
            <path
              key={k}
              d={`M ${pX - 40 + k * 40} ${pY - 50 - ph * 120} q 14 -18 0 -36 q -14 -18 0 -36`}
              stroke="#FFFFFF"
              strokeWidth={8}
              fill="none"
              strokeLinecap="round"
              opacity={Math.sin(ph * Math.PI) * 0.85}
            />
          );
        })}
      {/* slices while eating */}
      {t >= B.mom[0] + 1.55 && (
        <>
          <Slice x={h1[0] + facing * 10} y={h1[1] - 10} />
          <Slice x={mh[0] + 10} y={mh[1] - 10} />
        </>
      )}
      {/* the pieces, used one by one */}
      <Badge x={670} y={1000} t={t} at={B.knead[0] + 0.15} until={B.knead[1]}>
        <Piece i={0} x={0} y={0} S={70} shadow={false} />
      </Badge>
      <Badge x={725} y={1000} t={t} at={B.chop[0] + 0.15} until={B.chop[1]}>
        <Piece i={2} x={0} y={0} S={70} shadow={false} />
      </Badge>
      <Badge x={400} y={960} t={t} at={B.rest[0] + 0.6} until={B.rest[1]}>
        <g transform="scale(0.8)">
          <ThermoIcon />
        </g>
      </Badge>
      <Badge x={540} y={940} t={t} at={B.rest[0] + 0.8} until={B.rest[1]}>
        <g transform="scale(0.8)">
          <HourglassIcon t={prog(t, B.rest[0] + 0.9, B.rest[1] - 0.2)} />
        </g>
      </Badge>
      {/* hearts */}
      {t >= B.mom[0] + 1.5 &&
        [0, 1, 2].map((k) => {
          const ph = clamp((t - B.mom[0] - 1.5 - k * 0.2) / 1.2);
          return <Heart key={k} x={440 + (k - 1) * 50 + Math.sin(ph * 6 + k) * 12} y={1010 - ph * 160} s={1.2 + ph * 0.4} o={Math.sin(ph * Math.PI)} />;
        })}
    </Canvas>
  );
};

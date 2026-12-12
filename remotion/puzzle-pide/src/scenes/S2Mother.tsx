import React from 'react';
import {PALETTE, SCENES} from '../config';
import {clamp, prog, useSceneTime} from '../lib/anim';
import {CaptionCard} from '../lib/Caption';
import {ThoughtCloud} from '../lib/Cloud';
import {Canvas, KITCHEN, KitchenBack, KitchenFront} from '../lib/Sets';
import {Face, mixPose, Pose, POSE, StickFigure} from '../lib/StickFigure';

const SC = SCENES.mother;
const B = SC.beats;
const ink = PALETTE.ink;

const KNEAD_UP: Pose = {lean: 8, head: 12, a1: 50, e1: 40, a2: 46, e2: 42, l1: 4, k1: 0, l2: -4, k2: 0};
const KNEAD_DN: Pose = {lean: 16, head: 14, a1: 64, e1: 20, a2: 60, e2: 22, l1: 4, k1: 0, l2: -4, k2: 0};
const WATCH: Pose = {...POSE.relaxed, lean: 5, head: 14};

/** 0..1 press cycle while kneading (1 = pressed down). */
export const kneadCycle = (t: number, a: number, b: number, period: number) => {
  if (t < a || t > b) return {on: 0, c: 0};
  const on = Math.min(clamp((t - a) / 0.3), clamp((b - t) / 0.3));
  return {on, c: (1 - Math.cos(((t - a) / period) * Math.PI * 2)) / 2};
};

export const Dough: React.FC<{x: number; y: number; press: number; s?: number}> = ({x, y, press, s = 1}) => (
  <g transform={`translate(${x} ${y}) scale(${s * (1 + 0.16 * press)} ${s * (1 - 0.2 * press)})`}>
    <path d="M -56 0 C -60 -30 -30 -50 0 -50 C 30 -50 60 -30 56 0 Z" fill={PALETTE.dough} stroke={ink} strokeWidth={5} strokeLinejoin="round" />
    <path d="M -24 -22 Q -8 -12 8 -24" stroke="#E2C9A0" strokeWidth={5} fill="none" strokeLinecap="round" />
  </g>
);

export const FlourPuff: React.FC<{x: number; y: number; k: number}> = ({x, y, k}) =>
  k <= 0 || k >= 1 ? null : (
    <g opacity={1 - k}>
      {[-1, 0, 1].map((d) => (
        <circle key={d} cx={x + d * (30 + 40 * k)} cy={y - 10 - 30 * k - Math.abs(d) * 6} r={8 + 6 * k} fill="#FFFFFF" stroke="#E8DCC8" strokeWidth={2} />
      ))}
    </g>
  );

export const S2Mother: React.FC = () => {
  const t = useSceneTime();
  const top = KITCHEN.counterTop;
  const hipY = 1254;
  const momX = 290;
  const manX = 810;

  const mom = kneadCycle(t, B.motherKnead[0], B.motherKnead[1], 0.8);
  const momPose = mixPose(POSE.relaxed, mixPose(KNEAD_UP, KNEAD_DN, mom.c), mom.on);

  // the son first copies too fast, then finds her rhythm
  const fast = t < 2.6;
  const man = kneadCycle(t, B.manKnead[0], B.manKnead[1], fast ? 0.5 : 0.8);
  const manPose = mixPose(WATCH, mixPose(KNEAD_UP, KNEAD_DN, man.c), man.on);

  const aha = t >= B.aha;
  const manFace: Face = aha
    ? {eyes: t < B.aha + 1.2 ? 'happy' : 'open', mouth: 'bigSmile', brows: 'raised'}
    : man.on > 0.5
      ? {eyes: 'open', mouth: 'flat', brows: 'focus'}
      : {eyes: 'side', mouth: 'smile'};
  const momFace: Face = t > B.aha + 0.2 ? {eyes: 'happy', mouth: 'bigSmile'} : {eyes: 'open', mouth: 'smile'};

  const puff = (cyc: {on: number; c: number}, t0: number, period: number) => {
    if (cyc.on < 0.5) return -1;
    return ((t - t0) / period + 0.5) % 1; // puff right after each press
  };

  return (
    <>
    <Canvas>
      <KitchenBack sun={0.5} oven={false} />
      <StickFigure x={momX} y={hipY} pose={momPose} face={momFace} hair="bun" skirt apron="#F7C6C0" />
      <StickFigure x={manX} y={hipY} facing={-1} pose={manPose} face={manFace} />
      <KitchenFront />
      <Dough x={momX + 200} y={top} press={mom.c * mom.on} />
      <Dough x={manX - 200} y={top} press={man.c * man.on} s={0.92} />
      <FlourPuff x={momX + 200} y={top - 40} k={puff(mom, B.motherKnead[0], 0.8) * 1.6} />
      <FlourPuff x={manX - 200} y={top - 40} k={puff(man, B.manKnead[0], fast ? 0.5 : 0.8) * 1.6} />
      <ThoughtCloud hx={manX - 12} hy={hipY - 270} t={t} have={0} incoming={{i: 0, at: B.piece}} />
    </Canvas>
    <CaptionCard cap={SC.caption} t={t} end={SC.end - SC.start} />
    </>
  );
};

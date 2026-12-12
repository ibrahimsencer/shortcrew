import React from 'react';
import {Easing} from 'remotion';
import {PALETTE, SCENES} from '../config';
import {clamp, lerp, prog, sp, useSceneTime} from '../lib/anim';
import {CaptionCard} from '../lib/Caption';
import {ThoughtCloud} from '../lib/Cloud';
import {Canvas} from '../lib/Sets';
import {Face, mixPose, Pose, POSE, StickFigure, walkBob, walkPose} from '../lib/StickFigure';

const SC = SCENES.crossing;
const B = SC.beats;
const ink = PALETTE.ink;

const VP = {x: 560, y: 1080};
const BOT = {y: 1920, l: 180, r: 940};
const edgeL = (y: number) => lerp(VP.x, BOT.l, (y - VP.y) / (BOT.y - VP.y));
const edgeR = (y: number) => lerp(VP.x, BOT.r, (y - VP.y) / (BOT.y - VP.y));

const CROSSED: Pose = {lean: -2, head: -8, a1: 22, e1: -112, a2: 18, e2: -112, l1: 6, k1: 0, l2: -6, k2: 0};

const Car: React.FC<{d: number; color: string}> = ({d, color}) => {
  if (d <= 0.02 || d > 1.45) return null;
  const y = VP.y + d * (BOT.y - VP.y);
  const x = lerp(edgeL(y), edgeR(y), 0.6);
  const s = d * 1.35;
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <ellipse cx={0} cy={6} rx={170} ry={22} fill="rgba(0,0,0,0.2)" />
      <rect x={-150} y={-40} width={50} height={50} rx={10} fill={ink} />
      <rect x={100} y={-40} width={50} height={50} rx={10} fill={ink} />
      <path d="M -110 -150 Q -100 -200 -70 -205 L 70 -205 Q 100 -200 110 -150 Z" fill={color} stroke={ink} strokeWidth={7} strokeLinejoin="round" />
      <path d="M -88 -150 L -70 -192 L 70 -192 L 88 -150 Z" fill="#CFE8F7" stroke={ink} strokeWidth={5} strokeLinejoin="round" />
      <rect x={-165} y={-150} width={330} height={120} rx={30} fill={color} stroke={ink} strokeWidth={7} />
      <circle cx={-110} cy={-92} r={24} fill="#FFF2B0" stroke={ink} strokeWidth={5} />
      <circle cx={110} cy={-92} r={24} fill="#FFF2B0" stroke={ink} strokeWidth={5} />
      <rect x={-55} y={-104} width={110} height={36} rx={8} fill="#FFFFFF" stroke={ink} strokeWidth={4} opacity={0.8} />
    </g>
  );
};

const WalkIcon: React.FC<{color: string; walk?: boolean}> = ({color, walk}) => (
  <g fill="none" stroke={color} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round">
    <circle cx={0} cy={-22} r={7} fill={color} />
    {walk ? (
      <path d="M 0 -12 L -2 8 M -2 8 L -12 24 M -2 8 L 10 24 M 0 -8 L -12 2 M 0 -8 L 12 0" />
    ) : (
      <path d="M 0 -12 L 0 10 M 0 10 L -6 26 M 0 10 L 6 26 M 0 -8 L -10 6 M 0 -8 L 10 6" />
    )}
  </g>
);

export const S5Crossing: React.FC = () => {
  const t = useSceneTime();
  const hipY = 1254;
  const green = t >= B.green;

  // impatience: foot taps, arms crossed, then a breath and stillness
  const tapping = t >= B.tap[0] && t < B.calm;
  const lift = tapping ? Math.abs(Math.sin((Math.PI * (t - 0.4)) / 0.35)) : 0;
  const calm = sp(t, B.calm, {damping: 18, stiffness: 60});
  const breath = clamp(Math.sin(clamp((t - 1.8) / 1.4) * Math.PI));
  let pose: Pose = {...CROSSED, l1: 6 + 14 * lift, k1: 28 * lift, head: -8 + 6 * Math.sin(t * 5)};
  pose = mixPose(pose, {...POSE.relaxed, breathe: breath}, calm);

  // walk across when green
  const wk = prog(t, B.walk[0], B.walk[1], Easing.bezier(0.4, 0, 0.6, 1));
  const walking = t > B.walk[0] && t < B.walk[1];
  const manX = lerp(230, 870, wk);
  const phase = (manX - 230) / 50;
  if (walking) pose = walkPose(phase, Math.min(1, (t - B.walk[0]) / 0.25, (B.walk[1] - t) / 0.25));
  const tired = sp(t, B.tired, {damping: 20, stiffness: 60});
  if (t > B.walk[1]) pose = mixPose(POSE.relaxed, POSE.tired, tired);
  const bob = walking ? walkBob(phase) : 0;

  let face: Face;
  if (t >= B.tired) face = {eyes: 'tired', mouth: 'frown', brows: 'tired', sweat: tired > 0.5};
  else if (walking) face = {eyes: 'open', mouth: 'smile'};
  else if (t >= B.calm + 0.2 && t < B.calm + 0.9) face = {eyes: 'closed', mouth: 'neutral'};
  else if (t >= B.calm) face = {eyes: 'open', mouth: 'smile'};
  else face = {eyes: 'open', mouth: 'flat', brows: 'focus', look: 14};

  const jitter = prog(t, 3.9, 5.0);
  const car1 = Easing.in(Easing.quad)(clamp((t - 0.1) / 1.6)) * 1.5;
  const car2 = Easing.in(Easing.quad)(clamp((t - 1.9) / 1.3)) * 1.5;

  // zebra stripes
  const z1 = 1440;
  const z2 = 1570;
  const N = 8;
  const stripes = Array.from({length: N}).map((_, k) => {
    const u0 = (k + 0.2) / N;
    const u1 = (k + 0.8) / N;
    const p = (y: number, u: number) => `${lerp(edgeL(y), edgeR(y), u).toFixed(1)} ${y}`;
    return `M ${p(z1, u0)} L ${p(z1, u1)} L ${p(z2, u1)} L ${p(z2, u0)} Z`;
  });
  return (
    <>
      <Canvas bg="#EAF4FA">
        <defs>
          <linearGradient id="csky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#CFE9F8" />
            <stop offset="100%" stopColor="#FBF6EC" />
          </linearGradient>
        </defs>
        <rect x={0} y={0} width={1080} height={1100} fill="url(#csky)" />
        {/* skyline */}
        {[
          [0, 820, 170],
          [180, 760, 150],
          [340, 880, 130],
          [640, 800, 160],
          [810, 740, 140],
          [960, 850, 120],
        ].map(([x, y, w], k) => (
          <g key={k}>
            <rect x={x} y={y} width={w} height={1080 - y} fill="#E3DACB" stroke="#CFC4B2" strokeWidth={4} />
            {Array.from({length: Math.floor((1080 - y - 40) / 70)}).map((_, r) => (
              <g key={r}>
                <rect x={x + 24} y={y + 30 + r * 70} width={30} height={34} rx={4} fill="#F6F0E6" />
                <rect x={x + w - 54} y={y + 30 + r * 70} width={30} height={34} rx={4} fill="#F6F0E6" />
              </g>
            ))}
          </g>
        ))}
        {/* sidewalks + road */}
        <rect x={0} y={1080} width={1080} height={840} fill="#D9D2C5" />
        <path d={`M ${VP.x - 6} ${VP.y} L ${VP.x + 6} ${VP.y} L ${BOT.r} ${BOT.y} L ${BOT.l} ${BOT.y} Z`} fill="#55565C" />
        <path d={`M ${VP.x - 6} ${VP.y} L ${BOT.l} ${BOT.y} M ${VP.x + 6} ${VP.y} L ${BOT.r} ${BOT.y}`} stroke={ink} strokeWidth={6} />
        {[0.1, 0.28, 0.75, 0.95].map((k, n) => {
          const y1 = lerp(VP.y, BOT.y, k);
          const y2 = lerp(VP.y, BOT.y, k + 0.07);
          return <path key={n} d={`M ${VP.x} ${y1} L ${VP.x} ${y2}`} stroke="#F4D35E" strokeWidth={4 + k * 10} />;
        })}
        {stripes.map((d, k) => (
          <path key={k} d={d} fill="#F7F5EF" />
        ))}
        <path d="M 0 1080 L 1080 1080" stroke={ink} strokeWidth={5} opacity={0.5} />
        <Car d={car1} color="#E76F51" />
        <Car d={car2} color="#6C8EAD" />
        {/* pedestrian signal */}
        <rect x={86} y={1150} width={18} height={350} fill="#6B6B6B" stroke={ink} strokeWidth={5} />
        <rect x={35} y={940} width={120} height={226} rx={18} fill="#2A2A2A" stroke={ink} strokeWidth={6} />
        <circle cx={95} cy={1000} r={44} fill={green ? '#4A2222' : '#FF4D4D'} />
        {!green && <circle cx={95} cy={1000} r={60} fill="#FF4D4D" opacity={0.35} filter="url(#softBlur)" />}
        <circle cx={95} cy={1106} r={44} fill={green ? '#3DDC84' : '#1F3B2A'} />
        {green && <circle cx={95} cy={1106} r={60} fill="#3DDC84" opacity={0.4} filter="url(#softBlur)" />}
        <g transform="translate(95 1004)">
          <WalkIcon color={green ? '#6E3A3A' : '#FFFFFF'} />
        </g>
        <g transform="translate(95 1110)">
          <WalkIcon color={green ? '#FFFFFF' : '#335A43'} walk />
        </g>
        {/* impatience marks */}
        {tapping && (
          <g stroke={ink} strokeWidth={6} strokeLinecap="round" opacity={0.8}>
            <path d={`M ${manX + 70} ${hipY - 330} L ${manX + 95} ${hipY - 360}`} />
            <path d={`M ${manX + 86} ${hipY - 300} L ${manX + 122} ${hipY - 312}`} />
            <path d={`M ${manX + 60} ${hipY - 350} L ${manX + 66} ${hipY - 388}`} />
          </g>
        )}
        <StickFigure x={manX} y={hipY + bob} pose={pose} face={face} />
        <ThoughtCloud
          hx={manX + 10}
          hy={hipY - 270 + bob}
          t={t}
          have={t > B.piece + 1.4 ? 4 : 3}
          incoming={t > B.piece + 1.4 ? undefined : {i: 3, at: B.piece}}
          jitter={jitter}
        />
      </Canvas>
      <CaptionCard cap={SC.caption} t={t} end={SC.end - SC.start} />
    </>
  );
};

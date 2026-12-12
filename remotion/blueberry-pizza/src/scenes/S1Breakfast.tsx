import React from 'react';
import {PALETTE, SCENES} from '../config';
import {lerp, prog, sp, useSceneTime} from '../lib/anim';
import {Captions} from '../lib/Caption';
import {Notice, SceneCollects} from '../lib/Collect';
import {bagLocal, Figure, KID, Kid, mixPose, Pose, POSE, runPose, worldOf} from '../lib/Figure';
import {Icon} from '../lib/Icons';
import {Canvas, Floor, Window} from '../lib/Sets';

const SC = SCENES.breakfast;
const B = SC.beats;
const ink = PALETTE.ink;

const Cat: React.FC<{x: number; y: number; yawn: number; t: number}> = ({x, y, yawn, t}) => (
  <g transform={`translate(${x} ${y})`}>
    <path d={`M 50 -10 Q ${96 + Math.sin(t * 3) * 10} -30 ${80 + Math.sin(t * 3) * 14} -90`} stroke={ink} strokeWidth={14} fill="none" strokeLinecap="round" />
    <path d={`M 50 -10 Q ${96 + Math.sin(t * 3) * 10} -30 ${80 + Math.sin(t * 3) * 14} -90`} stroke="#FFA94D" strokeWidth={7} fill="none" strokeLinecap="round" />
    <path d="M -60 0 Q -64 -70 -10 -84 Q 50 -90 62 -30 Q 66 0 60 0 Z" fill="#FFA94D" stroke={ink} strokeWidth={6} strokeLinejoin="round" />
    <g transform={`translate(-26 ${-96 - yawn * 10}) rotate(${-yawn * 14})`}>
      <path d="M -40 -6 L -38 -52 L -14 -30 L 14 -30 L 38 -52 L 40 -6 Q 40 34 0 34 Q -40 34 -40 -6 Z" fill="#FFA94D" stroke={ink} strokeWidth={6} strokeLinejoin="round" />
      {yawn > 0.3 ? (
        <g>
          <path d="M -22 -4 Q -15 -10 -8 -4 M 8 -4 Q 15 -10 22 -4" stroke={ink} strokeWidth={4.5} fill="none" strokeLinecap="round" />
          <ellipse cx={0} cy={16} rx={10} ry={13 * yawn} fill="#C2452A" stroke={ink} strokeWidth={4} />
        </g>
      ) : (
        <g>
          <path d="M -22 -2 Q -15 4 -8 -2 M 8 -2 Q 15 4 22 -2" stroke={ink} strokeWidth={4.5} fill="none" strokeLinecap="round" />
          <path d="M -6 12 Q 0 17 6 12" stroke={ink} strokeWidth={4} fill="none" strokeLinecap="round" />
        </g>
      )}
      <path d="M -44 8 L -66 4 M -44 16 L -64 20 M 44 8 L 66 4 M 44 16 L 64 20" stroke={ink} strokeWidth={3} />
    </g>
  </g>
);

const KID_SIT: Pose = {...POSE.sit, a1: 40, e1: 60, a2: 30, e2: 50};

export const S1Breakfast: React.FC = () => {
  const t = useSceneTime();
  // grandpa spreads honey
  const spread = t > B.honeySpread[0] && t < B.honeySpread[1];
  const gloss = prog(t, B.honeySpread[0], B.honeySpread[1]);
  const gp: Pose = {...POSE.reach, lean: 16, head: 6, a1: 72 + (spread ? Math.sin(t * 15) * 9 : 0), e1: 18, a2: 30, e2: 50, l1: 86, k1: 88, l2: 80, k2: 88};
  // kid
  const lookCat = t > B.cat + 0.15 && t < B.standUp;
  const run = prog(t, B.standUp, SC.end - SC.start, (v) => v);
  const kidX = lerp(290, 1250, run);
  const notice1 = sp(t, B.notice1, {damping: 12, stiffness: 200});
  const sitPose = mixPose(KID_SIT, {...KID_SIT, lean: 12, head: -10, a1: 60, e1: 70}, notice1 * (1 - prog(t, B.cat, B.cat + 0.3)));
  const kidPose = t < B.standUp ? sitPose : runPose(t * 14);
  const kidY = t < B.standUp ? 1470 : lerp(1470, 1505, prog(t, B.standUp, B.standUp + 0.15)) - Math.abs(Math.sin(t * 14)) * 14;
  const kidFacing: 1 | -1 = lookCat ? -1 : 1;
  const kidFace =
    t < B.notice1
      ? {eyes: 'open' as const, mouth: 'smile' as const}
      : t < B.notice1 + 1.0
        ? {eyes: 'wide' as const, mouth: 'o' as const}
        : lookCat && t < B.notice2 + 0.9
          ? {eyes: 'wide' as const, mouth: 'o' as const}
          : {eyes: 'open' as const, mouth: 'bigSmile' as const};
  const bag = (tt: number): [number, number] => worldOf(bagLocal(kidPose, KID), kidX, kidY, 1.45, kidFacing);
  const yawn = prog(t, B.cat, B.cat + 0.35) * (1 - prog(t, B.cat + 1.0, B.cat + 1.3));
  const headTop: [number, number] = [kidX + (kidFacing === 1 ? 20 : -20), 1470 - 178 * 1.45 - 66 * 1.45 - 60];

  return (
    <>
      <Canvas bg="#FFF1D6">
        <rect x={0} y={0} width={1080} height={1700} fill="#FFF1D6" />
        <path d="M 0 1560 L 1080 1560" stroke="#F1D9AE" strokeWidth={10} />
        <Window x={80} y={480} w={360} h={380} top="#8FD3FF" bottom="#FFE9B8" id="w1">
          <circle cx={360} cy={600} r={54} fill="#FFD23F" stroke={ink} strokeWidth={5} />
          <path d="M 80 820 Q 200 760 300 800 Q 380 770 440 800 L 440 860 L 80 860 Z" fill="#9BD67A" />
        </Window>
        <rect x={56} y={876} width={410} height={26} rx={8} fill="#fff" stroke={ink} strokeWidth={6} />
        <Cat x={330} y={876} yawn={yawn} t={t} />
        {/* wall clock */}
        <g transform="translate(860 640)">
          <circle r={74} fill="#fff" stroke={ink} strokeWidth={6} />
          <path d="M 0 0 L 0 -48 M 0 0 L 38 0" stroke={ink} strokeWidth={7} strokeLinecap="round" />
          <circle r={7} fill={ink} />
        </g>
        <Floor y={1700} color="#E9C08B" />
        {/* stool + chair */}
        <g stroke={ink} strokeWidth={6} strokeLinejoin="round">
          <rect x={210} y={1478} width={150} height={26} rx={8} fill={PALETTE.wood} />
          <path d="M 230 1504 L 220 1700 M 340 1504 L 350 1700" />
          <rect x={840} y={1556} width={170} height={26} rx={8} fill={PALETTE.wood} />
          <path d="M 860 1582 L 860 1700 M 990 1582 L 990 1700 M 1000 1556 L 1010 1250" />
        </g>
        <Figure x={900} y={1556} s={1.25} facing={-1} pose={gp} hair="bald" glasses mustache shirt="#7FA7D9" face={{eyes: spread ? 'happy' : 'open', mouth: 'smile', look: 14}}
          front={(j) => (
            <g transform={`translate(${j.arm1.hand[0]} ${j.arm1.hand[1]}) rotate(${j.arm1.ang - 180})`}>
              <rect x={-6} y={-4} width={12} height={34} rx={4} fill="#8B5A33" stroke={ink} strokeWidth={4} />
              <path d="M -5 30 L -5 70 Q 0 78 5 70 L 5 30 Z" fill="#E0E0E0" stroke={ink} strokeWidth={4} />
            </g>
          )}
        />
        {/* table */}
        <g stroke={ink} strokeWidth={6}>
          <path d="M 470 1440 L 470 1700 M 730 1440 L 730 1700" />
          <rect x={430} y={1420} width={340} height={34} rx={8} fill={PALETTE.wood} />
        </g>
        <ellipse cx={620} cy={1414} rx={96} ry={18} fill="#fff" stroke={ink} strokeWidth={5} />
        <rect x={560} y={1370} width={110} height={44} rx={8} fill="#FFFDF5" stroke={ink} strokeWidth={5} />
        <rect x={566} y={1372} width={98 * gloss} height={14} rx={6} fill={PALETTE.honey} opacity={0.9} />
        <g transform="translate(720 1366) scale(0.75)">
          <Icon kind="honey" />
        </g>
        <Kid x={kidX} y={kidY} s={1.45} facing={kidFacing} pose={kidPose} face={kidFace} />
        <Notice t={t} at={B.notice1} x={headTop[0]} y={headTop[1]} />
        <Notice t={t} at={B.notice2} x={headTop[0]} y={headTop[1]} />
        <SceneCollects scene="breakfast" t={t} from={{honey: [615, 1330], cat: [310, 760]}} to={bag} />
      </Canvas>
      <Captions caps={SC.captions} t={t} end={SC.end - SC.start} />
    </>
  );
};

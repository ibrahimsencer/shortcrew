import React from 'react';
import {interpolateColors} from 'remotion';
import {PALETTE, SCENES} from '../config';
import {easeOut, prog, sp, useSceneTime, win} from '../lib/anim';
import {ThoughtCloud} from '../lib/Cloud';
import {Canvas, Floor, Window} from '../lib/Sets';
import {Face, mixPose, Pose, StickFigure} from '../lib/StickFigure';
import {FONT} from '../lib/Caption';

const ink = PALETTE.ink;
const B = SCENES.morning.beats;

const LYING: Pose = {lean: -90, head: 0, a1: 6, e1: 0, a2: 3, e2: 0, l1: 90, k1: 0, l2: 88, k2: 0};
const SITTING: Pose = {lean: 0, head: 0, a1: 22, e1: 14, a2: 12, e2: 12, l1: 90, k1: 0, l2: 88, k2: 0};
const STRETCH: Pose = {lean: -6, head: -16, a1: 142, e1: 22, a2: 218, e2: -22, l1: 90, k1: 0, l2: 88, k2: 0};

export const S1Morning: React.FC = () => {
  const t = useSceneTime();
  const sun = prog(t, B.sunRise[0], B.sunRise[1], easeOut);
  const sit = sp(t, B.sitUp[0], {damping: 15, stiffness: 70});
  const str = win(t, B.stretch[0], B.stretch[1], 0.5);
  let pose = mixPose(LYING, SITTING, sit);
  pose = mixPose(pose, STRETCH, str);
  const hipX = 600;
  const hipY = 1318;

  const asleep = t < B.blink;
  const blinking = t >= B.blink && t < B.blink + 0.14;
  const face: Face = asleep
    ? {eyes: 'sleep', mouth: 'neutral'}
    : str > 0.45
      ? {eyes: 'closed', mouth: 'yawn', look: 4}
      : {eyes: blinking ? 'sleep' : 'open', mouth: 'smile', look: 8};

  const wall = interpolateColors(sun, [0, 1], ['#E6DDEA', PALETTE.paper]);
  const skyTop = interpolateColors(sun, [0, 1], ['#4B4F8C', '#9ED3F5']);
  const skyBot = interpolateColors(sun, [0, 1], ['#F08A6A', '#FFE8B4']);
  const sunY = 900 - 300 * sun;

  // head position when seated (for the thought cloud)
  const headY = hipY - 270;
  return (
    <Canvas bg={wall}>
      <rect x={0} y={0} width={1080} height={1920} fill={wall} />
      <Window x={70} y={520} w={300} h={350} top={skyTop} bottom={skyBot} id="mwin">
        <g transform={`translate(220 ${sunY})`}>
          {Array.from({length: 10}).map((_, k) => (
            <path
              key={k}
              d="M 0 -78 L 0 -104"
              stroke="#FFC83D"
              strokeWidth={9}
              strokeLinecap="round"
              transform={`rotate(${k * 36 + t * 12})`}
              opacity={sun}
            />
          ))}
          <circle r={60} fill="#FFC83D" stroke="#F29E2E" strokeWidth={5} />
        </g>
        <path d="M 70 840 Q 150 800 230 835 T 370 830 L 370 870 L 70 870 Z" fill="#8CC79A" opacity={0.9} />
      </Window>
      {/* sunlight on the wall and bed */}
      <path d="M 70 880 L 370 880 L 820 1500 L 260 1500 Z" fill="#FFD77A" opacity={0.22 * sun} />
      <Floor y={1500} color="#EAD9BF" />
      {/* bed */}
      <rect x={230} y={1150} width={44} height={350} rx={16} fill={PALETTE.woodDark} stroke={ink} strokeWidth={6} />
      <rect x={990} y={1260} width={40} height={240} rx={14} fill={PALETTE.woodDark} stroke={ink} strokeWidth={6} />
      <rect x={250} y={1390} width={760} height={56} rx={10} fill={PALETTE.wood} stroke={ink} strokeWidth={6} />
      <rect x={260} y={1336} width={740} height={60} rx={18} fill="#FFFFFF" stroke={ink} strokeWidth={6} />
      <ellipse cx={340} cy={1316} rx={82} ry={30} fill="#FFFFFF" stroke={ink} strokeWidth={6} />
      <StickFigure x={hipX} y={hipY} pose={pose} face={face} feet={false} />
      {/* blanket over the legs */}
      <path
        d="M 470 1400 L 470 1322 Q 560 1286 690 1300 Q 820 1282 900 1300 Q 1000 1298 1004 1360 L 1004 1400 Z"
        fill="#BFD9F2"
        stroke={ink}
        strokeWidth={6}
        strokeLinejoin="round"
      />
      <path d="M 520 1345 L 990 1345" stroke="#8DB9E3" strokeWidth={8} strokeDasharray="22 16" />
      {/* Zzz while asleep */}
      {t < B.sitUp[0] + 0.3 &&
        [0, 1, 2].map((k) => {
          const ph = (t * 0.6 + k / 3) % 1;
          return (
            <text
              key={k}
              x={330 + ph * 90}
              y={1240 - ph * 150}
              fontFamily={FONT}
              fontWeight={900}
              fontSize={34 + ph * 26}
              fill={ink}
              opacity={Math.sin(ph * Math.PI) * (1 - prog(t, B.sitUp[0], B.sitUp[0] + 0.3))}
            >
              z
            </text>
          );
        })}
      <ThoughtCloud hx={hipX + 4} hy={headY} t={t} appear={sp(t, B.cloud, {damping: 13, stiffness: 110})} have={0} />
    </Canvas>
  );
};

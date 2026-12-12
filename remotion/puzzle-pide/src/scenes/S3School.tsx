import React from 'react';
import {PALETTE, SCENES} from '../config';
import {clamp, lerp, prog, sp, useSceneTime} from '../lib/anim';
import {CaptionCard} from '../lib/Caption';
import {ThoughtCloud} from '../lib/Cloud';
import {Canvas, Floor} from '../lib/Sets';
import {Face, mixPose, Pose, POSE, StickFigure} from '../lib/StickFigure';

const SC = SCENES.school;
const B = SC.beats;
const ink = PALETTE.ink;
const CHALK = '#F4F1E8';

const WRITE: Pose = {lean: 4, head: -18, a1: 150, e1: 10, a2: -4, e2: 10, l1: 5, k1: 0, l2: -5, k2: 0};
const POINT_JAR: Pose = {lean: 4, head: 8, a1: 76, e1: 2, a2: -6, e2: 10, l1: 5, k1: 0, l2: -5, k2: 0};

export const S3School: React.FC = () => {
  const t = useSceneTime();
  const hipY = 1254;
  const teachX = 250;
  const manX = 870;

  // teacher writes on the board (facing it), then turns to the jar
  const turned = t >= B.turn;
  const writing = prog(t, B.write[0], B.write[1]);
  const wPose: Pose = {...WRITE, a1: WRITE.a1 + 14 * Math.sin(t * 9), head: -18};
  const tPose = turned ? mixPose(POSE.stand, POINT_JAR, sp(t, B.turn, {damping: 16})) : mixPose(POSE.stand, wPose, prog(t, 0, 0.3));
  const tFace: Face = turned ? {eyes: 'open', mouth: 'smile'} : {eyes: 'open', mouth: 'neutral'};

  const rise = prog(t, B.rise[0], B.rise[1]);
  const aha = t >= B.aha;
  const manFace: Face = aha
    ? {eyes: t < B.aha + 1.2 ? 'happy' : 'open', mouth: 'bigSmile', brows: 'raised'}
    : rise > 0.1
      ? {eyes: 'wide', mouth: 'o', brows: 'raised'}
      : {eyes: 'open', mouth: 'smile'};
  const manPose: Pose = {...POSE.relaxed, head: aha ? -4 : 10, lean: 3};

  // jar
  const jx = 560;
  const jBottom = 1188;
  const jTop = 1048;
  const level = lerp(1140, 990, rise);
  return (
    <>
      <Canvas bg="#EEF1E8">
        <rect x={0} y={0} width={1080} height={1920} fill="#EEF1E8" />
        <rect x={0} y={1290} width={1080} height={210} fill="#E3E8DB" />
        {/* blackboard */}
        <rect x={40} y={460} width={530} height={410} rx={14} fill={PALETTE.woodDark} stroke={ink} strokeWidth={6} />
        <rect x={62} y={482} width={486} height={366} rx={6} fill="#2E4A3E" />
        <rect x={150} y={868} width={330} height={16} rx={6} fill={PALETTE.wood} stroke={ink} strokeWidth={4} />
        <defs>
          <clipPath id="chalk1">
            <rect x={62} y={540} width={486 * clamp(writing * 1.7)} height={110} />
          </clipPath>
          <clipPath id="chalk2">
            <rect x={62} y={650} width={486 * clamp(writing * 1.7 - 0.7)} height={100} />
          </clipPath>
        </defs>
        <g fontFamily="'Caveat', cursive" fontWeight={700} fill={CHALK} textAnchor="middle">
          <text x={305} y={620} fontSize={76} clipPath="url(#chalk1)">
            maya + sıcaklık
          </text>
          <text x={305} y={720} fontSize={76} clipPath="url(#chalk2)">
            = kabarma
          </text>
        </g>
        {/* chalk doodle: heat → rising dough */}
        <g stroke={CHALK} strokeWidth={5} fill="none" strokeLinecap="round" opacity={clamp(writing * 2 - 1)}>
          {[0, 1, 2].map((k) => (
            <path key={k} d={`M ${130 + k * 22} 835 q 8 -12 0 -24 q -8 -12 0 -24`} />
          ))}
          <path d="M 220 800 L 300 800 M 286 788 L 300 800 L 286 812" />
          <path d="M 340 830 L 440 830 L 434 800 Q 390 760 346 800 Z" />
          <path d="M 470 830 L 470 778 M 458 790 L 470 778 L 482 790" />
        </g>
        <Floor y={1500} color="#D9CDB8" />
        {/* lab table */}
        <rect x={380} y={1190} width={360} height={26} rx={8} fill={PALETTE.wood} stroke={ink} strokeWidth={6} />
        <path d="M 410 1216 L 410 1500 M 710 1216 L 710 1500" stroke={ink} strokeWidth={10} strokeLinecap="round" />
        {/* hot plate */}
        <rect x={490} y={1172} width={140} height={20} rx={6} fill="#555" stroke={ink} strokeWidth={4} />
        <rect x={505} y={1176} width={110} height={8} rx={4} fill="#FF6A2A" opacity={0.6 + 0.4 * Math.sin(t * 6) * 0.5} />
        {[0, 1, 2].map((k) => {
          const ph = (t * 0.8 + k / 3) % 1;
          return (
            <path
              key={k}
              d={`M ${470 + k * 90} ${1150 - ph * 90} q 10 -14 0 -28 q -10 -14 0 -28`}
              stroke="#FF8A3C"
              strokeWidth={5}
              fill="none"
              strokeLinecap="round"
              opacity={Math.sin(ph * Math.PI) * 0.8 * (k === 1 ? 0 : 1)}
            />
          );
        })}
        {/* jar: dough rises, little bubbles */}
        <path
          d={`M ${jx - 52} ${jBottom - 10} L ${jx - 52} ${level + 10} C ${jx - 52} ${level - 24 * rise} ${jx + 52} ${level - 24 * rise} ${jx + 52} ${level + 10} L ${jx + 52} ${jBottom - 10} Z`}
          fill={PALETTE.dough}
          stroke={ink}
          strokeWidth={4}
        />
        {rise > 0.55 && (
          <path
            d={`M ${jx - 58} ${jTop + 6} C ${jx - 58} ${level - 40 * rise} ${jx + 58} ${level - 40 * rise} ${jx + 58} ${jTop + 6} Z`}
            fill={PALETTE.dough}
            stroke={ink}
            strokeWidth={4}
          />
        )}
        {[0, 1, 2, 3].map((k) => (
          <circle key={k} cx={jx - 30 + k * 20} cy={1150 - k * 9} r={4 + (k % 2) * 2} fill="none" stroke="#E2C9A0" strokeWidth={3} opacity={rise > 0.05 ? 0.9 : 0} />
        ))}
        <rect x={jx - 60} y={jTop} width={120} height={jBottom - jTop} rx={22} fill="#DDEFFF" opacity={0.35} stroke={ink} strokeWidth={6} />
        <rect x={jx - 66} y={jTop - 8} width={132} height={18} rx={7} fill="#FFFFFF" stroke={ink} strokeWidth={5} />
        <path d={`M ${jx - 40} ${jTop + 30} L ${jx - 40} ${jBottom - 30}`} stroke="#FFFFFF" strokeWidth={7} strokeLinecap="round" opacity={0.7} />
        {/* thermometer in the jar */}
        <g transform={`translate(${jx + 30} ${jTop - 30}) rotate(12)`}>
          <rect x={-7} y={-40} width={14} height={90} rx={7} fill="#FFFFFF" stroke={ink} strokeWidth={4} />
          <rect x={-3} y={30 - 50 * (0.3 + 0.7 * rise)} width={6} height={50 * (0.3 + 0.7 * rise) + 10} rx={3} fill={PALETTE.tomato} />
        </g>
        <StickFigure x={teachX} y={hipY} facing={turned ? 1 : -1} pose={tPose} face={tFace} glasses />
        <StickFigure x={manX} y={hipY} facing={-1} pose={manPose} face={manFace} />
        <ThoughtCloud hx={manX - 12} hy={hipY - 270} t={t} have={1} incoming={{i: 1, at: B.piece}} />
      </Canvas>
      <CaptionCard cap={SC.caption} t={t} end={SC.end - SC.start} />
    </>
  );
};

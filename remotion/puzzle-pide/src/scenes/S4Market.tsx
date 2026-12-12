import React from 'react';
import {PALETTE, SCENES} from '../config';
import {clamp, easeOut, lerp, prog, sp, useSceneTime} from '../lib/anim';
import {CaptionCard} from '../lib/Caption';
import {ThoughtCloud} from '../lib/Cloud';
import {Pepper, Tomato} from '../lib/Icons';
import {Canvas, Floor} from '../lib/Sets';
import {Face, joints, mixPose, Pose, POSE, StickFigure, walkBob, walkPose, worldOf} from '../lib/StickFigure';

const SC = SCENES.market;
const B = SC.beats;
const ink = PALETTE.ink;

const OFFER: Pose = {lean: 8, head: 4, a1: 84, e1: 2, a2: 74, e2: 10, l1: 4, k1: 0, l2: -4, k2: 0};
const TAKE: Pose = {lean: 6, head: 2, a1: 84, e1: 4, a2: 76, e2: 8, l1: 5, k1: 0, l2: -5, k2: 0};
const HOLD: Pose = {lean: 0, head: 10, a1: 46, e1: 70, a2: 40, e2: 74, l1: 5, k1: 0, l2: -5, k2: 0};

export const S4Market: React.FC = () => {
  const t = useSceneTime();
  const hipY = 1254;
  const S = 1.2;
  const sellX = 260;

  // walk in from the right
  const w = prog(t, B.walk[0], B.walk[1], easeOut);
  const manX = lerp(1180, 720, w);
  const walking = t > B.walk[0] && t < B.walk[1] + 0.1;
  const phase = (1180 - manX) / 52;
  const walkAmp = walking ? clamp(1 - w * 0.6) : 0;

  const offer = sp(t, B.offer[0], {damping: 16, stiffness: 90}) * (1 - sp(t, B.take + 0.25, {damping: 18}));
  const sellPose = mixPose(POSE.relaxed, OFFER, offer);
  const reach = sp(t, B.offer[1] - 0.1, {damping: 16, stiffness: 100});
  const hold = sp(t, B.take + 0.15, {damping: 14, stiffness: 100});
  let manPose = walking ? walkPose(phase, walkAmp) : POSE.relaxed;
  manPose = mixPose(manPose, TAKE, reach * (1 - hold));
  manPose = mixPose(manPose, HOLD, hold);
  const bob = walking ? walkBob(phase, walkAmp) : 0;

  const given = t >= B.take;
  const sj = joints(sellPose);
  const mj = joints(manPose);
  const sH1 = worldOf(sj.arm1.hand, sellX, hipY, S, 1);
  const sH2 = worldOf(sj.arm2.hand, sellX, hipY, S, 1);
  const mH1 = worldOf(mj.arm1.hand, manX, hipY + bob, S, -1);
  const mH2 = worldOf(mj.arm2.hand, manX, hipY + bob, S, -1);
  const tom = given ? mH1 : sH1;
  const pep = given ? mH2 : sH2;

  const manFace: Face = given ? {eyes: t < B.take + 1.4 ? 'happy' : 'open', mouth: 'bigSmile', brows: 'raised'} : {eyes: 'open', mouth: 'smile'};
  const sellFace: Face = {eyes: offer > 0.4 ? 'happy' : 'open', mouth: 'bigSmile'};

  const stripes = 9;
  const aw0 = 20;
  const aw1 = 540;
  const sw = (aw1 - aw0) / stripes;
  return (
    <>
      <Canvas bg="#F7EFDF">
        <rect x={0} y={0} width={1080} height={1920} fill="#F7EFDF" />
        {/* distant stalls */}
        <g opacity={0.35}>
          <rect x={600} y={1230} width={460} height={270} fill="#E7D6BC" />
          <path d="M 590 1160 L 1080 1160 L 1080 1230 L 590 1230 Z" fill="#9CC9A5" />
        </g>
        <Floor y={1500} color="#E3D3B5" planks={false} />
        {[...Array(14)].map((_, k) => (
          <ellipse key={k} cx={40 + k * 80 + (k % 2) * 30} cy={1560 + (k % 3) * 90} rx={26} ry={9} fill="#D3C2A2" />
        ))}
        {/* stall posts and awning */}
        <rect x={40} y={700} width={22} height={800} fill={PALETTE.woodDark} stroke={ink} strokeWidth={5} />
        <rect x={500} y={700} width={22} height={800} fill={PALETTE.woodDark} stroke={ink} strokeWidth={5} />
        <rect x={aw0 - 10} y={630} width={aw1 - aw0 + 20} height={30} rx={8} fill={PALETTE.woodDark} stroke={ink} strokeWidth={5} />
        {Array.from({length: stripes}).map((_, k) => (
          <path
            key={k}
            d={`M ${aw0 + k * sw} 660 L ${aw0 + (k + 1) * sw} 660 L ${aw0 + (k + 1) * sw} 740 Q ${aw0 + (k + 0.5) * sw} 780 ${aw0 + k * sw} 740 Z`}
            fill={k % 2 ? '#FFF7EC' : '#E04F45'}
            stroke={ink}
            strokeWidth={4}
            strokeLinejoin="round"
          />
        ))}
        {/* seller behind the table */}
        <StickFigure x={sellX} y={hipY} pose={sellPose} face={sellFace} cap apron="#BFE3C8" />
        {/* table + crates */}
        <rect x={20} y={1215} width={530} height={28} rx={8} fill={PALETTE.wood} stroke={ink} strokeWidth={6} />
        <rect x={40} y={1243} width={490} height={257} fill="#B98252" stroke={ink} strokeWidth={6} />
        {[1300, 1370, 1440].map((y) => (
          <path key={y} d={`M 40 ${y} L 530 ${y}`} stroke={ink} strokeWidth={3} opacity={0.35} />
        ))}
        {/* tomato crate */}
        {[
          [100, 1150],
          [150, 1150],
          [200, 1150],
          [125, 1112],
          [175, 1112],
          [150, 1078],
        ].map(([x, y], k) => (
          <Tomato key={k} x={x} y={y} r={26} />
        ))}
        <rect x={66} y={1150} width={170} height={65} rx={6} fill="#D9A066" stroke={ink} strokeWidth={5} />
        {/* pepper crate */}
        {[
          [330, 1150, -8],
          [420, 1155, 10],
          [370, 1120, 4],
          [460, 1125, -12],
        ].map(([x, y, r], k) => (
          <Pepper key={k} x={x} y={y} s={0.85} rot={r} />
        ))}
        <rect x={286} y={1150} width={214} height={65} rx={6} fill="#D9A066" stroke={ink} strokeWidth={5} />
        {/* chalk sign */}
        <g transform="translate(150 1000) rotate(-6)">
          <path d="M 0 60 L 0 110" stroke={ink} strokeWidth={6} />
          <rect x={-62} y={0} width={124} height={62} rx={8} fill="#2E4A3E" stroke={ink} strokeWidth={5} />
          <text x={0} y={46} textAnchor="middle" fontFamily="'Caveat', cursive" fontWeight={700} fontSize={44} fill="#F4F1E8">
            taze!
          </text>
        </g>
        {/* the customer */}
        <StickFigure x={manX} y={hipY + bob} facing={-1} pose={manPose} face={manFace} />
        <Tomato x={tom[0]} y={tom[1] - 8} r={24} />
        <Pepper x={pep[0]} y={pep[1] - 4} s={0.7} rot={given ? 10 : -10} />
        <ThoughtCloud hx={manX - 12} hy={hipY - 270 + bob} t={t} have={2} incoming={{i: 2, at: B.piece}} />
      </Canvas>
      <CaptionCard cap={SC.caption} t={t} end={SC.end - SC.start} />
    </>
  );
};

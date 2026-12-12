import React from 'react';
import {PALETTE, SCENES} from '../config';
import {clamp, lerp, prog, useSceneTime} from '../lib/anim';
import {Captions} from '../lib/Caption';
import {Notice, SceneCollects} from '../lib/Collect';
import {BagShape, bagLocal, KID, Kid, mixPose, Pose, POSE, walkBob, walkPose, worldOf} from '../lib/Figure';
import {Icon} from '../lib/Icons';
import {mixHex} from '../lib/Pizza';
import {Canvas, Sparkle} from '../lib/Sets';

const SC = SCENES.park;
const B = SC.beats;
const ink = PALETTE.ink;
const KX = 470;
const HIP = 1340;
const LIE_HIP: [number, number] = [600, 1490];
const BAG_GROUND: [number, number] = [190, 1470];
const LIE: Pose = {lean: 0, head: 6, a1: 12, e1: 10, a2: -10, e2: 10, l1: 46, k1: 80, l2: 4, k2: 4};
const POINT_UP: Pose = {...LIE, a1: 96, e1: 4};

const Bush: React.FC<{x: number; y: number; picked: number}> = ({x, y, picked}) => (
  <g transform={`translate(${x} ${y})`}>
    {[[-90, -60, 90], [0, -120, 110], [90, -60, 90], [-30, -40, 100], [60, -30, 90]].map(([cx, cy, r], k) => (
      <circle key={k} cx={cx} cy={cy} r={r} fill={k % 2 ? '#3E9E4F' : '#4DB35E'} stroke={ink} strokeWidth={6} />
    ))}
    {[[-110, -90], [-60, -150], [10, -190], [70, -130], [120, -70], [-20, -80], [40, -60], [-80, -20], [100, -10], [-140, -40]].map(([bx, by], k) =>
      k < 2 && picked > k * 0.5 ? null : (
        <g key={k}>
          <circle cx={bx} cy={by} r={17} fill={PALETTE.berry} stroke={ink} strokeWidth={4} />
          <circle cx={bx - 5} cy={by - 5} r={4} fill="#B9B6FF" />
        </g>
      ),
    )}
  </g>
);

const Tree: React.FC<{x: number; y: number}> = ({x, y}) => (
  <g transform={`translate(${x} ${y})`}>
    <rect x={-26} y={-300} width={52} height={300} fill="#9B6A3C" stroke={ink} strokeWidth={6} />
    {[[-90, -360, 120], [60, -400, 130], [-10, -500, 140], [110, -300, 90], [-130, -270, 90]].map(([cx, cy, r], k) => (
      <circle key={k} cx={cx} cy={cy} r={r} fill={k % 2 ? '#5CC26E' : '#4DB35E'} stroke={ink} strokeWidth={6} />
    ))}
  </g>
);

const PizzaCloud: React.FC<{x: number; y: number; m: number; t: number}> = ({x, y, m, t}) => {
  const w = Math.sin(t * 2) * 4;
  return (
    <g transform={`translate(${x} ${y + w})`}>
      <g opacity={1 - m} transform={`scale(${1 - m * 0.2})`}>
        <path d="M -150 50 a 60 60 0 0 1 20 -100 a 80 80 0 0 1 150 -20 a 60 60 0 0 1 100 70 a 50 50 0 0 1 -20 50 Z" fill="#fff" stroke={ink} strokeWidth={6} strokeLinejoin="round" />
      </g>
      <g opacity={m} transform={`scale(${0.8 + m * 0.2}) rotate(${-8 + m * 8})`}>
        <path d="M -170 -70 Q 0 -110 170 -70 Q 190 -40 160 -20 L 0 150 L -160 -20 Q -190 -40 -170 -70 Z" fill="#fff" stroke={ink} strokeWidth={6} strokeLinejoin="round" />
        <path d="M -150 -40 Q 0 -78 150 -40" stroke="#F3E3C0" strokeWidth={22} fill="none" strokeLinecap="round" />
        {[[-60, 0], [30, -10], [0, 60], [80, 10], [-20, 100]].map(([cx, cy], k) => (
          <circle key={k} cx={cx} cy={cy} r={15} fill="#C9C3FF" stroke={ink} strokeWidth={3} />
        ))}
      </g>
    </g>
  );
};

export const S3Park: React.FC = () => {
  const t = useSceneTime();
  const sunset = prog(t, B.sunset[0], B.sunset[1]);
  const skyTop = mixHex('#8FD3FF', '#6B5BD6', sunset);
  const skyBot = mixHex('#DFF4FF', '#FFB36B', sunset);
  const grass = mixHex('#8ED97F', '#6FA86A', sunset);
  // kid standing part
  const walkIn = prog(t, -0.3, 0.2, (v) => v);
  const kx = lerp(330, KX, walkIn);
  const lying = prog(t, B.lie + 0.1, B.lie + 0.45);
  const reach1 = Math.max(prog(t, 0.35, 0.55) * (1 - prog(t, 0.6, 0.75)), prog(t, 0.7, 0.85) * (1 - prog(t, 0.9, 1.0)));
  const toMouth = prog(t, 0.95, 1.1) * (1 - prog(t, 1.35, 1.55));
  let pose: Pose = t < 0.2 ? walkPose(t * 14, 1) : POSE.stand;
  pose = mixPose(pose, {...POSE.reach, a1: 64, e1: 6, lean: 14}, reach1);
  pose = mixPose(pose, POSE.eat, toMouth);
  // ball: look down & catch-ish
  const ballLook = prog(t, B.ball[0], B.ball[0] + 0.2) * (1 - prog(t, B.ball[1], B.ball[1] + 0.2));
  pose = mixPose(pose, {...POSE.watch, lean: 4, head: 18}, ballLook);
  const bfly = prog(t, B.butterfly[0], B.butterfly[0] + 0.2) * (1 - prog(t, B.butterfly[1] - 0.2, B.butterfly[1]));
  pose = mixPose(pose, {...POSE.cheer, a2: 10, e2: 20, l1: 6, k1: 0, l2: -6, k2: 0, head: -18}, bfly * 0.7);
  const lipsOn = t > 1.15;
  const lips = lipsOn ? '#5B26C4' : undefined;
  const standFace =
    t > 1.0 && t < 1.7
      ? {eyes: 'wide' as const, mouth: 'chew' as const, lips}
      : (t > 2.0 && t < 2.6) || (t > 3.1 && t < 3.6)
        ? {eyes: 'wide' as const, mouth: 'o' as const, lips}
        : {eyes: 'open' as const, mouth: 'bigSmile' as const, lips};
  const hipY = HIP + (t < 0.2 ? walkBob(t * 14) : 0);
  // lying part
  const cloudM = prog(t, B.cloudMorph[0], B.cloudMorph[1]);
  const point = prog(t, B.cloudMorph[0] - 0.2, B.cloudMorph[0] + 0.1) * (1 - prog(t, 5.6, 5.9));
  const liePose = mixPose(LIE, POINT_UP, point);
  const lieFace = t > 4.9 && t < 5.6 ? {eyes: 'wide' as const, mouth: 'bigO' as const, lips} : {eyes: (t > 6 ? 'happy' : 'open') as any, mouth: 'bigSmile' as const, lips};
  const bagOff = prog(t, B.lie, B.lie + 0.3);
  const standBag = worldOf(bagLocal(pose, KID), kx, hipY, 1.45, 1);
  const bagPos: [number, number] = t < B.lie ? standBag : [lerp(standBag[0], BAG_GROUND[0], bagOff), lerp(standBag[1], BAG_GROUND[1], bagOff) - Math.sin(bagOff * Math.PI) * 80];
  const head: [number, number] = t < B.lie ? [kx + 25, hipY - 244 * 1.45 - 60] : [LIE_HIP[0] - 178 * 1.45, LIE_HIP[1] - 160];
  // ball path
  const bu = t - B.ball[0];
  const ballX = 60 + clamp(bu / 1.2) * 300;
  const ballY = bu < 0 ? 0 : bu < 0.3 ? lerp(1100, 1520, (bu / 0.3) ** 2) : 1520 - Math.sin(clamp((bu - 0.3) / 0.35) * Math.PI) * 120 * (bu < 0.65 ? 1 : 0);
  // butterfly
  const bfx = KX + 40 + Math.sin((t - 3) * 3) * 160;
  const bfy = 1000 + Math.cos((t - 3) * 4.2) * 60;
  const flap = Math.abs(Math.sin(t * 22));
  // montage props
  const kiteX = 820 + Math.sin(t * 1.5) * 30;
  const birdX = 1180 - (t - 5.6) * 700;

  return (
    <>
      <Canvas>
        <defs>
          <linearGradient id="parkSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={skyTop} />
            <stop offset="100%" stopColor={skyBot} />
          </linearGradient>
        </defs>
        <rect x={0} y={0} width={1080} height={1300} fill="url(#parkSky)" />
        <circle cx={870} cy={lerp(650, 1200, sunset)} r={70} fill={mixHex('#FFD23F', '#FF7A3D', sunset)} stroke={ink} strokeWidth={5} />
        <PizzaCloud x={600} y={600} m={cloudM} t={t} />
        <path d="M -40 1300 Q 300 1150 600 1260 Q 860 1170 1120 1280 L 1120 1920 L -40 1920 Z" fill={mixHex('#6FC46F', '#5B8F5A', sunset)} stroke={ink} strokeWidth={6} />
        <rect x={0} y={1330} width={1080} height={600} fill={grass} />
        <path d="M 0 1330 L 1080 1330" stroke={ink} strokeWidth={6} />
        <Tree x={110} y={1340} />
        <Bush x={800} y={1530} picked={prog(t, 0.45, 0.9)} />
        {/* flower + snail (montage) */}
        <g transform="translate(940 1690)">
          <path d="M 0 0 L 0 -90" stroke="#3E9E4F" strokeWidth={8} />
          <g transform="translate(0 -110) scale(0.9)">
            <Icon kind="flower" />
          </g>
        </g>
        <g transform={`translate(${640 + (t - 6.5) * 12} 1640) scale(0.9)`}>
          <Icon kind="snail" />
        </g>
        {t > 5.2 && (
          <g>
            <path d={`M ${kiteX} 820 Q ${kiteX - 120} 1000 ${kiteX - 300} 1340`} stroke={ink} strokeWidth={3} fill="none" />
            <g transform={`translate(${kiteX} 780) rotate(${Math.sin(t * 2.4) * 10}) scale(1.4)`}>
              <Icon kind="kite" />
            </g>
          </g>
        )}
        {t > 5.6 && t < 8.2 && (
          <g transform={`translate(${birdX} ${960 + Math.sin(t * 5) * 20})`}>
            <path d={`M -40 0 Q -20 ${-30 * flap} 0 0 Q 20 ${-30 * flap} 40 0`} stroke={ink} strokeWidth={7} fill="none" strokeLinecap="round" />
          </g>
        )}
        {/* ball */}
        {bu > 0 && (
          <g transform={`translate(${ballX} ${ballY - 34}) rotate(${bu * 400})`}>
            <Icon kind="ball" />
          </g>
        )}
        {/* bag on the ground */}
        {t >= B.lie && (
          <g transform={`translate(${bagPos[0]} ${bagPos[1]}) rotate(${-20 * bagOff}) scale(1.45)`}>
            <BagShape />
          </g>
        )}
        {lying < 1 ? (
          <Kid x={lerp(kx, LIE_HIP[0], lying)} y={lerp(hipY, LIE_HIP[1], lying)} rot={-90 * lying} s={1.45} pose={mixPose(pose, LIE, lying)} face={standFace} noBag={t >= B.lie} />
        ) : (
          <Kid x={LIE_HIP[0]} y={LIE_HIP[1]} rot={-90} s={1.45} pose={liePose} face={lieFace} noBag />
        )}
        {/* butterfly */}
        {t > B.butterfly[0] - 0.2 && t < B.butterfly[1] + 0.6 && (
          <g transform={`translate(${bfx} ${bfy}) scale(${0.3 + 0.7 * flap} 1) scale(0.9)`}>
            <Icon kind="butterfly" />
          </g>
        )}
        {cloudM > 0 && cloudM < 1 && [0, 1, 2].map((k) => <Sparkle key={k} x={600 + (k - 1) * 200} y={520 + (k % 2) * 140} r={30 * Math.sin(cloudM * Math.PI)} />)}
        <Notice t={t} at={1.05} x={head[0]} y={head[1]} />
        <Notice t={t} at={5.0} x={head[0]} y={head[1]} />
        <SceneCollects
          scene="park"
          t={t}
          from={{blueberry: [800, 1380], ball: [ballX, 1440], butterfly: [bfx, bfy], cloud: [600, 600], kite: [kiteX, 780], flower: [940, 1600], bird: [birdX, 960], snail: [640, 1600]}}
          to={() => (t < B.lie ? worldOf(bagLocal(pose, KID), kx, hipY, 1.45, 1) : bagPos)}
        />
      </Canvas>
      <Captions caps={SC.captions} t={t} end={SC.end - SC.start} />
    </>
  );
};

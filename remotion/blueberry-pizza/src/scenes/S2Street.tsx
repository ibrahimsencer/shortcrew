import React from 'react';
import {PALETTE, SCENES} from '../config';
import {clamp, prog, useSceneTime} from '../lib/anim';
import {Captions, FONT} from '../lib/Caption';
import {Notice, SceneCollects} from '../lib/Collect';
import {bagLocal, Figure, KID, Kid, mixPose, POSE, walkBob, walkPose, worldOf} from '../lib/Figure';
import {Canvas} from '../lib/Sets';

const SC = SCENES.street;
const ink = PALETTE.ink;
const V = 270; // px/s
const STOP: [number, number] = [4.0, 5.9];
const speed = (t: number) => (t < STOP[1] ? 1 - prog(t, STOP[0] - 0.5, STOP[0]) : prog(t, STOP[1], STOP[1] + 0.4));
/** camera x (world), integrated from the speed profile */
const camAt = (t: number) => {
  let x = 0;
  const dt = 1 / 60;
  for (let u = 0; u < t; u += dt) x += V * speed(u) * dt;
  return x;
};
const KID_SX = 330;
const JUMP: [number, number] = [6.55, 6.95];
const PUDDLE_WX = camAt(6.95) + KID_SX + 10;
const PIZZERIA_WX = 1560;
const DOG_WX = 930;

const BUILDINGS = [
  {x: -260, w: 300, h: 560, c: '#FFD6A5'},
  {x: 40, w: 280, h: 680, c: '#BDE0FE'},
  {x: 320, w: 320, h: 520, c: '#CDEAC0'},
  {x: 640, w: 300, h: 640, c: '#FFC8DD'},
  {x: 940, w: 300, h: 560, c: '#E4D4F4'},
  {x: 1240, w: 320, h: 700, c: '#FDE2A7'},
  {x: 1960, w: 300, h: 600, c: '#BDE0FE'},
  {x: 2260, w: 320, h: 680, c: '#CDEAC0'},
];

const Building: React.FC<{x: number; w: number; h: number; c: string}> = ({x, w, h, c}) => {
  const base = 1180;
  const cols = Math.floor(w / 100);
  const rows = Math.floor((h - 120) / 140);
  return (
    <g>
      <rect x={x} y={base - h} width={w} height={h} fill={c} stroke={ink} strokeWidth={6} />
      {Array.from({length: rows}).flatMap((_, r) =>
        Array.from({length: cols}).map((__, k) => (
          <rect key={`${r}-${k}`} x={x + 30 + k * ((w - 60) / cols) + 8} y={base - h + 50 + r * 140} width={(w - 60) / cols - 16} height={90} rx={8} fill="#fff" stroke={ink} strokeWidth={5} />
        )),
      )}
    </g>
  );
};

const Dog: React.FC<{x: number; y: number; t: number}> = ({x, y, t}) => {
  const spin = t > 0.4 && t < 1.7;
  const a = spin ? Math.sin((t - 0.4) * 9) * 1 : 0;
  const flip = spin ? (Math.floor((t - 0.4) * 3.2) % 2 ? -1 : 1) : 1;
  return (
    <g transform={`translate(${x} ${y}) scale(${flip} 1)`}>
      <ellipse cx={0} cy={-6} rx={80} ry={14} fill="rgba(0,0,0,0.12)" />
      <path d={`M -60 -70 Q ${-100 + a * 10} ${-110 - a * 20} ${-80 + a * 16} -130`} stroke={ink} strokeWidth={12} fill="none" strokeLinecap="round" />
      <rect x={-70} y={-110} width={120} height={60} rx={30} fill="#E9C9A0" stroke={ink} strokeWidth={6} />
      <path d="M -50 -54 L -54 -8 M -20 -54 L -18 -8 M 20 -54 L 18 -8 M 40 -54 L 46 -8" stroke={ink} strokeWidth={9} strokeLinecap="round" />
      <g transform={`translate(54 -116) rotate(${a * 12})`}>
        <circle r={36} fill="#E9C9A0" stroke={ink} strokeWidth={6} />
        <path d="M -24 -24 Q -46 -10 -36 22 Q -22 10 -18 -6 Z" fill="#8B5A33" stroke={ink} strokeWidth={5} strokeLinejoin="round" />
        <circle cx={12} cy={-6} r={5} fill={ink} />
        <ellipse cx={32} cy={6} rx={8} ry={6} fill={ink} />
        <path d="M 10 18 Q 20 26 30 18" stroke={ink} strokeWidth={4} fill="none" />
        {spin && <path d="M 18 22 q 2 16 -4 18" stroke="#FF7A8A" strokeWidth={7} fill="none" strokeLinecap="round" />}
      </g>
    </g>
  );
};

const Bus: React.FC<{x: number}> = ({x}) => (
  <g transform={`translate(${x} 1290)`}>
    <rect x={-270} y={-250} width={540} height={220} rx={30} fill="#FFC83D" stroke={ink} strokeWidth={7} />
    {[0, 1, 2, 3].map((k) => (
      <rect key={k} x={-200 + k * 115} y={-220} width={92} height={80} rx={10} fill="#BDE7FF" stroke={ink} strokeWidth={5} />
    ))}
    <rect x={-262} y={-220} width={52} height={150} rx={8} fill="#BDE7FF" stroke={ink} strokeWidth={5} />
    <rect x={-200} y={-122} width={420} height={18} fill="#E8433A" />
    <rect x={-170} y={-300} width={120} height={56} rx={10} fill={ink} />
    <text x={-110} y={-258} textAnchor="middle" fontFamily={FONT} fontWeight={900} fontSize={44} fill={PALETTE.gold}>
      42
    </text>
    <circle cx={-160} cy={-28} r={40} fill={ink} />
    <circle cx={-160} cy={-28} r={16} fill="#bbb" />
    <circle cx={170} cy={-28} r={40} fill={ink} />
    <circle cx={170} cy={-28} r={16} fill="#bbb" />
  </g>
);

const Pizzeria: React.FC<{x: number; t: number}> = ({x, t}) => {
  const toss = (at: number) => {
    const u = t - at;
    if (u < 0 || u > 0.85) return 0;
    return Math.sin((u / 0.85) * Math.PI);
  };
  const h = Math.max(toss(4.3), toss(5.15));
  const chefPose = h > 0.05 ? mixPose(POSE.stand, POSE.cheer, Math.min(1, h * 2.5)) : {...POSE.stand, a1: 60, e1: 60, a2: 50, e2: 60};
  return (
    <g>
      <rect x={x} y={500} width={400} height={680} fill="#FFF3E0" stroke={ink} strokeWidth={6} />
      <rect x={x + 30} y={540} width={340} height={110} rx={16} fill="#E8433A" stroke={ink} strokeWidth={6} />
      <text x={x + 200} y={622} textAnchor="middle" fontFamily={FONT} fontWeight={900} fontSize={78} fill="#fff" letterSpacing={6}>
        PİZZA
      </text>
      <defs>
        <clipPath id="pzwin">
          <rect x={x + 40} y={820} width={320} height={300} rx={10} />
        </clipPath>
      </defs>
      <rect x={x + 40} y={820} width={320} height={300} rx={10} fill="#FFE2B8" stroke={ink} strokeWidth={6} />
      <g clipPath="url(#pzwin)">
        <circle cx={x + 290} cy={1000} r={60} fill="#FF8A3D" opacity={0.35} />
        <Figure x={x + 200} y={1190} s={0.95} pose={chefPose} hat="chef" mustache apron="#fff" shirt="#fff" face={{eyes: h > 0.3 ? 'happy' : 'open', mouth: 'bigSmile', look: 0}} />
        {h > 0.02 && (
          <g transform={`translate(${x + 200} ${880 - h * 40}) rotate(${t * 720}) scale(1 0.35)`}>
            <circle r={70} fill={PALETTE.dough} stroke={ink} strokeWidth={8} />
          </g>
        )}
        <rect x={x + 40} y={1080} width={320} height={40} fill={PALETTE.wood} stroke={ink} strokeWidth={5} />
      </g>
      {/* awning */}
      {Array.from({length: 8}).map((_, k) => (
        <path key={k} d={`M ${x - 10 + k * 52.5} 700 L ${x + 42.5 + k * 52.5} 700 L ${x + 42.5 + k * 52.5} 770 Q ${x + 16 + k * 52.5} 800 ${x - 10 + k * 52.5} 770 Z`} fill={k % 2 ? '#fff' : '#E8433A'} stroke={ink} strokeWidth={5} />
      ))}
    </g>
  );
};

export const S2Street: React.FC = () => {
  const t = useSceneTime();
  const cam = camAt(Math.max(0, t));
  const sx = (wx: number) => wx - cam;
  const walking = speed(t) > 0.05 && !(t > JUMP[0] && t < JUMP[1]);
  const phase = cam / 42;
  const jump = prog(t, JUMP[0], JUMP[1], (v) => v);
  const jumpY = t > JUMP[0] && t < JUMP[1] ? -Math.sin(jump * Math.PI) * 130 : 0;
  const amp = speed(t);
  const watching = t > STOP[0] - 0.2 && t < STOP[1];
  let pose = walkPose(phase, amp);
  if (watching) pose = mixPose(pose, {...POSE.watch, head: -14, lean: 2}, prog(t, STOP[0] - 0.3, STOP[0]) * (1 - prog(t, STOP[1] - 0.15, STOP[1])));
  if (t > JUMP[0] - 0.1 && t < JUMP[1] + 0.15) pose = mixPose(pose, POSE.cheer, Math.sin(clamp((t - JUMP[0] + 0.1) / (JUMP[1] - JUMP[0] + 0.25)) * Math.PI));
  const hipY = 1340 + (walking ? walkBob(phase, amp) : 0) + jumpY;
  const face =
    t > 6.9 && t < 8
      ? {eyes: 'happy' as const, mouth: 'bigSmile' as const}
      : watching
        ? {eyes: (t > 4.8 && t < 5.6 ? 'wide' : 'up') as any, mouth: 'o' as const}
        : (t > 1.1 && t < 1.8) || (t > 2.7 && t < 3.3)
          ? {eyes: 'wide' as const, mouth: 'o' as const}
          : {eyes: 'open' as const, mouth: 'smile' as const};
  const bag = (): [number, number] => worldOf(bagLocal(pose, KID), KID_SX, hipY, 1.45, 1);
  const busX = 1250 - (t - 1.9) * 800;
  const head: [number, number] = [KID_SX + 25, hipY - 178 * 1.45 - 66 * 1.45 - 60];
  const splashU = t - 6.95;
  const boatRock = Math.sin(t * 5) * 6 + (splashU > 0 && splashU < 1 ? Math.sin(splashU * 20) * 12 * (1 - splashU) : 0);
  const busOn = t > 1.8 && t < 3.8;

  return (
    <>
      <Canvas bg="#BFE6FF">
        <rect x={0} y={0} width={1080} height={1200} fill="#BFE6FF" />
        {[[200, 330], [760, 420], [1300, 300]].map(([x, y], k) => (
          <g key={k} transform={`translate(${((x - cam * 0.15) % 1400 + 1400) % 1400 - 160} ${y})`} fill="#fff" stroke={ink} strokeWidth={5}>
            <path d="M -70 20 a 34 34 0 0 1 10 -56 a 46 46 0 0 1 84 -10 a 34 34 0 0 1 50 40 a 26 26 0 0 1 -10 26 Z" />
          </g>
        ))}
        <g transform={`translate(${-cam} 0)`}>
          {BUILDINGS.map((b, k) => (
            <Building key={k} {...b} />
          ))}
          <Pizzeria x={PIZZERIA_WX} t={t} />
        </g>
        {/* road */}
        <rect x={0} y={1180} width={1080} height={120} fill="#8D8FA3" />
        {Array.from({length: 8}).map((_, k) => (
          <rect key={k} x={((k * 200 - cam) % 1600 + 1600) % 1600 - 200} y={1234} width={110} height={12} rx={6} fill="#fff" />
        ))}
        {busOn && <Bus x={busX} />}
        <rect x={0} y={1296} width={1080} height={20} fill="#C9C9D6" stroke={ink} strokeWidth={5} />
        <rect x={0} y={1316} width={1080} height={604} fill="#E6E4EE" />
        {Array.from({length: 7}).map((_, k) => (
          <path key={k} d={`M ${((k * 260 - cam) % 1820 + 1820) % 1820 - 260} 1316 l -60 604`} stroke="#D2D0DC" strokeWidth={5} />
        ))}
        {/* puddle + boat */}
        <g transform={`translate(${sx(PUDDLE_WX)} 1560)`}>
          <ellipse cx={0} cy={0} rx={190} ry={44} fill="#7CC6F2" stroke={ink} strokeWidth={5} />
          <ellipse cx={-40} cy={-8} rx={70} ry={10} fill="#fff" opacity={0.5} />
          <g transform={`translate(80 -14) rotate(${boatRock}) scale(0.9)`}>
            <path d="M -50 0 L 50 0 L 34 24 L -34 24 Z" fill="#fff" stroke={ink} strokeWidth={5} strokeLinejoin="round" />
            <path d="M 0 0 L 0 -50 L 34 -8 Z" fill="#fff" stroke={ink} strokeWidth={5} strokeLinejoin="round" />
          </g>
        </g>
        <Kid x={KID_SX} y={hipY} s={1.45} pose={pose} face={face} />
        <Dog x={sx(DOG_WX)} y={1600} t={t} />
        {splashU > 0 && splashU < 0.7 &&
          Array.from({length: 12}).map((_, k) => {
            const a = Math.PI + (k / 11) * Math.PI;
            const v = 380 + (k % 3) * 120;
            return <circle key={k} cx={KID_SX + Math.cos(a) * v * splashU} cy={1560 + Math.sin(a) * v * splashU + 1400 * splashU * splashU} r={11 - k % 3 * 2} fill="#7CC6F2" stroke={ink} strokeWidth={3} />;
          })}
        <Notice t={t} at={1.15} x={head[0]} y={head[1]} />
        <Notice t={t} at={2.75} x={head[0]} y={head[1]} />
        <Notice t={t} at={4.85} x={head[0]} y={head[1]} />
        <SceneCollects
          scene="street"
          t={t}
          from={{dog: [sx(DOG_WX) + 50, 1480], bus: [busX, 1120], dough: [sx(PIZZERIA_WX) + 200, 860], boat: [sx(PUDDLE_WX) + 80, 1520]}}
          to={bag}
        />
      </Canvas>
      <Captions caps={SC.captions} t={t} end={SC.end - SC.start} />
    </>
  );
};

import React from 'react';
import {interpolateColors} from 'remotion';
import {PALETTE, PIECES, SCENES} from '../config';
import {clamp, easeInOut, easeOut, lerp, prog, sp, useSceneTime} from '../lib/anim';
import {CaptionCard} from '../lib/Caption';
import {CLOUD, cloudCenter, SLOTS, ThoughtCloud} from '../lib/Cloud';
import {assembledPos, Piece} from '../lib/Puzzle';
import {Canvas, Floor, Window} from '../lib/Sets';
import {Face, Pose, StickFigure} from '../lib/StickFigure';

const SC = SCENES.meditation;
const B = SC.beats;
const ink = PALETTE.ink;

const SIT: Pose = {lean: 0, head: 0, a1: 30, e1: -18, a2: -30, e2: 18, l1: 70, k1: 150, l2: -70, k2: -150};

const HIP = {x: 540, y: 1440};
const HEAD = {x: 540, y: 1170};
const ORBIT = {x: 540, y: 1130, rx: 385, ry: 220};
const ASM = {x: 540, y: 660, S: 150};
const ORBIT_S = 118; // apparent size while orbiting
const BASE_ANG = [205, 295, 25, 115];

type PieceState = {x: number; y: number; rot: number; scale: number; front: boolean; glow: number};

/** where every piece is at scene second t */
const pieceStates = (t: number): PieceState[] => {
  const [cx, cy] = cloudCenter(HEAD.x, HEAD.y);
  return PIECES.map((_, i) => {
    // orbit
    const ang = ((BASE_ANG[i] + (t - 1) * 24) * Math.PI) / 180;
    const depth = Math.sin(ang);
    const ox = ORBIT.x + Math.cos(ang) * ORBIT.rx;
    const oy = ORBIT.y + depth * ORBIT.ry;
    const oScale = ((0.92 + 0.12 * depth) * ORBIT_S) / ASM.S;
    const oRot = 18 * Math.sin(t * 0.8 + i * 1.7);
    // from the cloud into the orbit
    const sl = SLOTS[i];
    const leave = prog(t, B.leave[0] + i * 0.18, B.leave[1] - 0.4 + i * 0.12, easeInOut);
    let x = lerp(cx + sl.x, ox, leave);
    let y = lerp(cy + sl.y, oy, leave);
    let rot = lerp(sl.rot, oRot, leave);
    let scale = lerp(CLOUD.pieceS / ASM.S, oScale, leave);
    let front = leave < 0.6 ? true : depth > 0; // in front of the fading cloud while leaving it

    // pull toward the assembly; w = 0 orbit, 1 at target
    const [ax, ay] = assembledPos(i, ASM.x, ASM.y, ASM.S);
    let tx = ax;
    let ty = ay;
    let trot = 0;
    let w = 0;
    let glow = 0;

    // try 1: orange + blue almost meet, then bounce back
    if (t >= B.try1[0] && t < B.try1[1] && i <= 1) {
      const go = prog(t, B.try1[0] + i * 0.1, B.try1[0] + 1.4, easeInOut);
      const back = sp(t, B.try1[0] + 1.9, {damping: 10, stiffness: 80});
      w = go * (1 - back);
      const gap = 30 + 6 * Math.sin(t * 18) * clamp((t - B.try1[0] - 1.4) * 3) * (1 - back);
      tx = ax + (i === 0 ? -gap : gap);
      ty = ay + (i === 0 ? -8 : 10);
      trot = i === 0 ? -8 : 10;
    }
    // try 2: three lock, purple arrives turned the wrong way, all scatter
    if (t >= B.try2[0] && t < B.try2[1]) {
      const scatter = sp(t, B.try2[0] + 2.95, {damping: 12, stiffness: 90});
      if (i <= 2) {
        const lockAt = [1.15, 1.15, 1.55][i];
        const go = prog(t, B.try2[0] + i * 0.12, B.try2[0] + lockAt, easeInOut);
        w = go * (1 - scatter);
        glow = clamp(1 - Math.abs(t - B.try2[0] - lockAt) * 3);
        // scatter flings them outward a bit past the orbit
        tx = ax + (ax - ASM.x) * 0.0;
        ty = ay;
      } else {
        const go = prog(t, B.try2[0] + 1.6, B.try2[0] + 2.45, easeInOut);
        const shake = Math.sin(t * 40) * 7 * clamp(1 - Math.abs(t - B.try2[0] - 2.6) * 2.5);
        w = go * (1 - scatter);
        tx = ax + 46 + shake;
        ty = ay + 34;
        trot = 90 + shake;
      }
    }
    // try 3: slow and calm. purple last, turning into place: "tık"
    if (t >= B.try3[0]) {
      if (i <= 2) {
        const lockAt = [0.95, 1.25, 1.55][i];
        w = prog(t, B.try3[0] + i * 0.15, B.try3[0] + lockAt, easeInOut);
        glow = clamp(1 - Math.abs(t - B.try3[0] - lockAt) * 3);
      } else {
        const arrive = B.burst;
        w = prog(t, B.try3[0] + 1.1, arrive, easeInOut);
        trot = lerp(180, 0, prog(t, B.try3[0] + 1.1, arrive, easeOut));
        glow = clamp(1 - Math.abs(t - arrive) * 2.5);
      }
    }
    if (w !== 0) {
      x = lerp(x, tx, w);
      y = lerp(y, ty, w);
      rot = lerp(rot, trot, w);
      scale = lerp(scale, 1, clamp(w));
      if (w > 0.5) front = true;
    }
    return {x, y, rot, scale, front, glow};
  });
};

export const S6Meditation: React.FC = () => {
  const t = useSceneTime();
  const dim = prog(t, B.dim[0], B.dim[1]);
  const done = t >= B.burst;
  const bloom = prog(t, B.burst, B.burst + 1.2, easeOut);
  const reveal = prog(t, B.burst + 0.05, B.burst + 0.5);
  const breathe = (1 - Math.cos((t / 3.8) * Math.PI * 2)) / 2;

  const states = pieceStates(t);
  const cloudFade = prog(t, B.leave[0] + 0.3, B.leave[0] + 1.3);
  const pop = done ? 1 + 0.06 * Math.sin(clamp((t - B.burst) / 0.35) * Math.PI) : 1;
  const floatY = done ? Math.sin((t - B.burst) * 2) * 6 : 0;

  const face: Face = done && t > B.burst + 0.25
    ? {eyes: t < B.burst + 1.4 ? 'happy' : 'open', mouth: 'bigSmile', look: 0, blush: true}
    : t < 0.8
      ? {eyes: 'tired', mouth: 'frown', brows: 'tired', look: 0}
      : {eyes: 'closed', mouth: 'smile', look: 0};

  const wall = interpolateColors(dim, [0, 1], ['#F1E4D3', '#CFC3D9']);
  const overlay = 0.42 * dim * (1 - bloom);
  const sky1 = interpolateColors(dim, [0, 1], ['#F7A26B', '#2E2F6B']);
  const sky2 = interpolateColors(dim, [0, 1], ['#FFD9A0', '#B5658C']);

  const drawPiece = (i: number) => {
    const s = states[i];
    return (
      <Piece
        key={i}
        i={i}
        x={done ? assembledPos(i, ASM.x, ASM.y, ASM.S)[0] : s.x}
        y={(done ? assembledPos(i, ASM.x, ASM.y, ASM.S)[1] : s.y) + floatY}
        rot={done ? 0 : s.rot}
        S={ASM.S}
        scale={done ? 1 : s.scale}
        glow={done ? 1 - bloom * 0.6 : s.glow}
        reveal={reveal}
        t={t}
        shadow={!done}
      />
    );
  };

  return (
    <>
      <Canvas bg={wall}>
        <rect x={0} y={0} width={1080} height={1920} fill={wall} />
        <Window x={70} y={600} w={260} h={330} top={sky1} bottom={sky2} id="mdwin">
          <circle cx={250} cy={700} r={30} fill="#FFF4D6" opacity={dim} />
          <circle cx={264} cy={690} r={28} fill={sky1} opacity={dim} />
          {[
            [110, 650],
            [170, 720],
            [130, 800],
            [210, 640],
          ].map(([x, y], k) => (
            <circle key={k} cx={x} cy={y} r={3.5} fill="#FFFFFF" opacity={dim * (0.5 + 0.5 * Math.sin(t * 3 + k))} />
          ))}
        </Window>
        <Floor y={1500} color="#E2D2BC" />
        {/* plant */}
        <g transform="translate(930 1500)">
          <path d="M -40 0 L -32 -80 L 32 -80 L 40 0 Z" fill="#C97B4A" stroke={ink} strokeWidth={5} />
          {[-40, -15, 10, 35].map((a, k) => (
            <path key={k} d={`M 0 -80 Q ${a} -150 ${a * 1.6} ${-190 + Math.abs(a)}`} stroke="#3E8E5B" strokeWidth={10} fill="none" strokeLinecap="round" />
          ))}
        </g>
        {/* candle */}
        <g transform="translate(180 1500)">
          <circle cx={0} cy={-104} r={60} fill="#FFB347" opacity={0.25 + 0.1 * Math.sin(t * 9)} filter="url(#softBlur)" />
          <rect x={-16} y={-70} width={32} height={70} rx={6} fill="#FFF6E5" stroke={ink} strokeWidth={5} />
          <path
            d={`M 0 -112 Q ${10 + Math.sin(t * 11) * 3} -90 0 -76 Q -10 -90 0 -112 Z`}
            fill="#FFB020"
            stroke="#E0701A"
            strokeWidth={3}
          />
        </g>
        {/* mat */}
        <ellipse cx={540} cy={1506} rx={250} ry={30} fill="#B7A3D6" stroke={ink} strokeWidth={5} />
        {/* golden calm after the click */}
        <defs>
          <linearGradient id="goldbg" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#FFE6A8" />
            <stop offset="55%" stopColor="#FFD3B0" />
            <stop offset="100%" stopColor="#F7C1C9" />
          </linearGradient>
          <radialGradient id="burst" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFF7D6" stopOpacity={1} />
            <stop offset="45%" stopColor="#FFD45A" stopOpacity={0.75} />
            <stop offset="100%" stopColor="#FFC83D" stopOpacity={0} />
          </radialGradient>
        </defs>
        <rect x={0} y={0} width={1080} height={1500} fill="url(#goldbg)" opacity={bloom * 0.92} />
        <rect x={0} y={0} width={1080} height={1920} fill="#1E1A3A" opacity={overlay} />
        {/* breath rings */}
        {[0, 1, 2].map((k) => {
          const ph = ((t - 1) / 3.8 + k / 3) % 1;
          if (t < 1) return null;
          return (
            <circle
              key={k}
              cx={HIP.x}
              cy={HIP.y - 120}
              r={60 + ph * 300}
              fill="none"
              stroke={done ? '#FFFFFF' : '#E9E2FF'}
              strokeWidth={6}
              opacity={(1 - ph) * 0.55}
            />
          );
        })}
        {/* back half of the orbit */}
        {!done && states.map((s, i) => (!s.front ? drawPiece(i) : null))}
        <StickFigure x={HIP.x} y={HIP.y} pose={{...SIT, breathe}} face={face} feet={false} />
        {/* mudra circles */}
        <circle cx={HIP.x + 68} cy={HIP.y - 10} r={9} fill="none" stroke={ink} strokeWidth={5} />
        <circle cx={HIP.x - 68} cy={HIP.y - 10} r={9} fill="none" stroke={ink} strokeWidth={5} />
        <ThoughtCloud hx={HEAD.x} hy={HEAD.y} t={t} have={4} appear={1 - cloudFade} fadePieces={1} />
        {/* golden burst */}
        {done && (
          <g opacity={1 - prog(t, B.burst + 1.6, B.burst + 2.6) * 0.6}>
            <circle cx={ASM.x} cy={ASM.y} r={140 + 380 * bloom} fill="url(#burst)" />
            {Array.from({length: 16}).map((_, k) => {
              const a = (k / 16) * Math.PI * 2 + t * 0.25;
              const r0 = 200 + 60 * bloom;
              const r1 = r0 + 140 * bloom * (k % 2 ? 0.6 : 1);
              return (
                <path
                  key={k}
                  d={`M ${ASM.x + Math.cos(a) * r0} ${ASM.y + Math.sin(a) * r0} L ${ASM.x + Math.cos(a) * r1} ${ASM.y + Math.sin(a) * r1}`}
                  stroke="#FFC83D"
                  strokeWidth={10}
                  strokeLinecap="round"
                  opacity={0.9}
                />
              );
            })}
            {Array.from({length: 12}).map((_, k) => {
              const a = k * 2.399;
              const r = 160 + 320 * prog(t, B.burst, B.burst + 1.6, easeOut) * (0.6 + 0.4 * ((k * 7) % 5) / 5);
              return (
                <path
                  key={k}
                  d="M 0 -14 L 4 -4 L 14 0 L 4 4 L 0 14 L -4 4 L -14 0 L -4 -4 Z"
                  fill="#FFFFFF"
                  transform={`translate(${ASM.x + Math.cos(a) * r} ${ASM.y + Math.sin(a) * r}) scale(${1 - prog(t, B.burst + 0.8, B.burst + 2)})`}
                />
              );
            })}
          </g>
        )}
        {/* front half / assembling pieces */}
        <g transform={done ? `translate(${ASM.x} ${ASM.y}) scale(${pop}) translate(${-ASM.x} ${-ASM.y})` : undefined}>
          {states.map((s, i) => (done || s.front ? drawPiece(i) : null))}
        </g>
        {/* tiny flash where pieces lock */}
        {[B.try2[0] + 1.15, B.try2[0] + 1.55, B.try3[0] + 0.95, B.try3[0] + 1.25, B.try3[0] + 1.55].map((at, k) => {
          const f = clamp((t - at) / 0.35);
          if (f <= 0 || f >= 1) return null;
          return <circle key={k} cx={ASM.x} cy={ASM.y} r={40 + 120 * f} fill="none" stroke="#FFFFFF" strokeWidth={8 * (1 - f)} opacity={1 - f} />;
        })}
      </Canvas>
      <CaptionCard cap={SC.caption} t={t} end={SC.end - SC.start} />
    </>
  );
};

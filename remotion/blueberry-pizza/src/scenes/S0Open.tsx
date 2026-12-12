import React from 'react';
import {AbsoluteFill} from 'remotion';
import {LABELS, PALETTE, SCENES} from '../config';
import {clamp, prog, useSceneTime} from '../lib/anim';
import {Captions, FONT} from '../lib/Caption';
import {Kid, mixPose, Pose, POSE} from '../lib/Figure';
import {Pizza, Slice} from '../lib/Pizza';
import {Canvas, Lamp, Sparkle, Table, Window} from '../lib/Sets';

const SC = SCENES.open;
const HOLD: Pose = {...POSE.stand, a1: 70, e1: 70, a2: 20, e2: 60};
const EAT: Pose = {...POSE.stand, lean: 2, head: 6, a1: 120, e1: 104, a2: 20, e2: 60};

export type CloseUpOpts = {
  joyAt?: number; // arms up with the slice
  offer?: number; // 0..1 hold the slice out to the right
  bite2?: number; // 0..1 second (bigger) bite
  plate?: [number, number]; // plate position override
  extra?: React.ReactNode; // drawn behind the table (mom)
};

/** Night kitchen close-up: the kid bites the purple pizza. Backgrounds run wide so the camera can zoom out. */
export const KitchenCloseUp: React.FC<{t: number; bite: number} & CloseUpOpts> = ({t, bite, joyAt, offer = 0, bite2 = 0, plate = [810, 1620], extra}) => {
  const reach = prog(t, 0.1, bite - 0.12) * (1 - 0.35 * prog(t, bite + 0.05, bite + 0.4));
  let pose = mixPose(HOLD, EAT, reach);
  const joy = joyAt !== undefined ? prog(t, joyAt, joyAt + 0.25) : 0;
  pose = mixPose(pose, {...POSE.cheer, a2: 200, e2: 10}, joy * (1 - offer));
  pose = mixPose(pose, {...POSE.offer, a1: 78, e1: 0}, offer);
  const bitten = t >= bite;
  const chewing = bitten && t < bite + 2.4 && joy < 0.5;
  const bliss = prog(t, bite + 0.25, bite + 0.6);
  const hop = joy > 0 && offer < 0.5 ? -Math.abs(Math.sin((t - joyAt!) * 7)) * 40 * (1 - prog(t, joyAt! + 1.2, joyAt! + 1.5)) : 0;
  const bob = bitten && joy === 0 ? Math.sin((t - bite) * 9) * 4 * bliss : 0;
  const face = joy > 0.5
    ? {eyes: (offer > 0.5 ? 'open' : 'star') as any, mouth: 'bigSmile' as const, look: 16, lips: '#5B26C4', blush: 1}
    : !bitten
      ? {eyes: (t > bite - 0.5 ? 'wide' : 'open') as any, mouth: (t > bite - 0.45 ? 'bigO' : 'smile') as any, look: 16}
      : {
          eyes: (bliss > 0.5 ? 'happy' : 'wide') as any,
          mouth: (chewing ? (Math.floor((t - bite) / 0.16) % 2 ? 'full' : 'chew') : 'bigSmile') as any,
          look: 16,
          lips: '#5B26C4',
          blush: 0.5 + 0.5 * bliss,
        };
  const sliceRot = (-18 + 30 * (1 - reach) - 40 * joy) * (1 - offer) - 8 * offer;
  return (
    <g>
      <rect x={-1500} y={-2000} width={4080} height={5000} fill="#2E3160" />
      <Window x={700} y={430} w={300} h={380} top="#141838" bottom="#2E3A7A" id="w0">
        <circle cx={900} cy={540} r={50} fill="#FFF3C4" />
        {[[760, 500], [820, 640], [950, 700], [740, 740]].map(([x, y], k) => (
          <circle key={k} cx={x} cy={y} r={4} fill="#fff" opacity={0.5 + 0.5 * Math.sin(t * 3 + k)} />
        ))}
      </Window>
      <Lamp x={430} y={330} cone={1300} />
      {extra}
      <Kid
        x={430}
        y={1660 + bob * 0.5 + hop}
        s={2.5}
        pose={{...pose, head: pose.head + bob * 0.6}}
        face={face}
        hat="chef"
        noBag
        front={(j) => (
          <g transform={`translate(${j.arm1.hand[0]} ${j.arm1.hand[1]}) rotate(${sliceRot})`}>
            <Slice len={150} bite={bitten ? 1 + bite2 * 0.6 : 0} id="s0slice" />
          </g>
        )}
      />
      <Table x={-900} w={2900} y={1560} cloth long />
      <g transform={`translate(${plate[0]} ${plate[1]})`}>
        <ellipse cx={0} cy={8} rx={210} ry={70} fill="#fff" stroke={PALETTE.ink} strokeWidth={6} />
        <Pizza r={170} persp={0.32} stage={{}} id="s0pz" />
      </g>
      {bitten &&
        [0, 1, 2, 3, 4].map((k) => {
          const u = t - bite;
          if (u > 0.7) return null;
          const x = 560 + k * 22 + u * (60 + k * 30);
          const y = 1210 + u * 300 + 900 * u * u - k * 8;
          return <circle key={k} cx={x} cy={y} r={7} fill={k % 2 ? PALETTE.crust : '#35308F'} stroke={PALETTE.ink} strokeWidth={2} />;
        })}
      {bliss > 0 && joy === 0 &&
        [0, 1, 2, 3].map((k) => {
          const a = t * 1.4 + (k * Math.PI) / 2;
          return <Sparkle key={k} x={470 + Math.cos(a) * 270} y={1130 + Math.sin(a) * 190} r={36 * bliss * (0.7 + 0.3 * Math.sin(t * 6 + k))} />;
        })}
    </g>
  );
};

const Rewind: React.FC<{t: number}> = ({t}) => {
  const on = clamp((t - SC.beats.rewind) / 0.12);
  if (on <= 0) return null;
  const blink = Math.floor(t * 6) % 2 === 0;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {/* scanlines */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background: 'repeating-linear-gradient(0deg, rgba(255,255,255,0.07) 0px, rgba(255,255,255,0.07) 3px, transparent 3px, transparent 9px)',
          opacity: on,
        }}
      />
      <div style={{position: 'absolute', left: 0, right: 0, top: ((t * 900) % 2100) - 200, height: 60, background: 'rgba(255,255,255,0.18)', opacity: on}} />
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 230,
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          gap: 22,
          opacity: on * (blink ? 1 : 0.55),
        }}
      >
        <svg width={120} height={70} viewBox="0 0 120 70">
          <path d="M 58 5 L 8 35 L 58 65 Z M 112 5 L 62 35 L 112 65 Z" fill="#fff" />
        </svg>
        <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 70, color: '#fff', letterSpacing: 6, textShadow: '4px 4px 0 #E23A2E'}}>{LABELS.rewind}</div>
      </div>
    </AbsoluteFill>
  );
};

export const S0Open: React.FC = () => {
  const t = useSceneTime();
  const rw = SC.beats.rewind;
  const tt = t < rw ? t : Math.max(0, rw - (t - rw) * 2.4);
  const shake = t > rw ? Math.sin(t * 90) * 6 : 0;
  const flash = prog(t, SC.beats.flash - 0.05, SC.end - SC.start);
  return (
    <>
      <AbsoluteFill style={{transform: `translateX(${shake}px)`, filter: t > rw ? 'saturate(0.55) contrast(1.15) hue-rotate(-12deg)' : undefined}}>
        <Canvas bg="#2E3160">
          <KitchenCloseUp t={tt} bite={SC.beats.bite} />
        </Canvas>
      </AbsoluteFill>
      <Captions caps={SC.captions} t={t} end={SC.end - SC.start} />
      <Rewind t={t} />
      <AbsoluteFill style={{background: '#fff', opacity: flash}} />
    </>
  );
};

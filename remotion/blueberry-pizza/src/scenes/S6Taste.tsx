import React from 'react';
import {AbsoluteFill} from 'remotion';
import {PALETTE, SCENES} from '../config';
import {clamp, lerp, prog, sp, useSceneTime} from '../lib/anim';
import {Figure, Heart, mixPose, Pose, POSE, walkPose} from '../lib/Figure';
import {Canvas, Confetti, Sparkle} from '../lib/Sets';
import {KitchenCloseUp} from './S0Open';

const SC = SCENES.taste;
const B = SC.beats;
const ink = PALETTE.ink;
const MOM_X = 1010;
const MOM_HIP = 1720;
const MOM_S = 2.9;
const PIVOT: [number, number] = [560, 1480];

export const S6Taste: React.FC = () => {
  const t = useSceneTime();
  const frozen = t > B.freeze[0] && t < B.freeze[1];
  const tt = frozen ? B.freeze[0] : t;
  const zoomIn = frozen ? 1 + 0.08 * prog(t, B.freeze[0], B.freeze[1], (v) => v) : 1;
  const zoom = zoomIn * lerp(1, 0.7, prog(t, B.wide, B.wide + 0.6));
  const offer = prog(t, B.offer, B.offer + 0.35) * (1 - prog(t, B.momJoy + 0.2, B.momJoy + 0.5));
  const momBite = t > B.momBite;
  // mom
  const walk = prog(t, B.mom, B.mom + 0.6, (v) => v);
  const momX = lerp(MOM_X + 520, MOM_X, walk);
  const lean = prog(t, B.momBite - 0.35, B.momBite) * (1 - prog(t, B.momBite + 0.2, B.momBite + 0.5));
  const hug = prog(t, B.momJoy + 0.4, B.momJoy + 0.8);
  let momPose: Pose = walk < 1 ? walkPose(t * 12, 0.8) : POSE.arms;
  momPose = mixPose(momPose, {...POSE.reach, lean: 24, head: 6, a1: 40, e1: 60}, lean);
  momPose = mixPose(momPose, {...POSE.stand, a1: 60, e1: 100, a2: 50, e2: 100, head: -6}, hug);
  const momFace =
    t > B.momJoy
      ? {eyes: 'heart' as const, mouth: 'bigSmile' as const, look: 14, blush: 0.8}
      : momBite
        ? {eyes: 'closed' as const, mouth: (Math.floor((t - B.momBite) / 0.16) % 2 ? 'chew' : 'neutral') as any, look: 14}
        : {eyes: 'side' as const, mouth: 'flat' as const, brows: 'skeptic' as const, look: 14};
  const plate: [number, number] = [lerp(810, 930, hug), lerp(1620, 1280, hug)];
  const lit = prog(t, B.light, B.light + 0.12);
  const flashL = t > B.light && t < B.light + 0.3 ? 0.35 * (1 - (t - B.light) / 0.3) : 0;
  const shake = t > B.joy && t < B.joy + 0.25 ? Math.sin(t * 100) * 8 : 0;

  const mom = (
    <g>
      <Figure x={momX} y={MOM_HIP} s={MOM_S} facing={-1} pose={momPose} face={momFace} hair="bun" shirt="#2A9D8F" skirt="#E76F51" />
      {t > B.momJoy &&
        [0, 1, 2, 3, 4].map((k) => {
          const u = t - B.momJoy - k * 0.12;
          if (u < 0) return null;
          const y = 900 - u * 260 - k * 30;
          return (
            <g key={k} opacity={1 - clamp((u - 1.0) / 0.4)}>
              <Heart x={momX - 260 + k * 110 + Math.sin(u * 5 + k) * 20} y={y} r={22 + (k % 2) * 8} />
            </g>
          );
        })}
    </g>
  );

  return (
    <>
      <AbsoluteFill style={{filter: frozen ? 'grayscale(1) contrast(1.1)' : undefined, transform: `translateX(${shake}px)`}}>
        <Canvas bg="#2E3160">
          <g transform={`translate(${PIVOT[0]} ${PIVOT[1]}) scale(${zoom}) translate(${-PIVOT[0]} ${-PIVOT[1]})`}>
            <KitchenCloseUp t={tt} bite={B.bite} joyAt={B.joy} offer={offer} bite2={momBite ? 1 : 0} plate={plate} extra={t > B.mom ? mom : null} />
            <Confetti t={t} at={B.joy} x={520} y={1100} n={60} spread={1100} />
            {t > B.momJoy && [0, 1, 2].map((k) => <Sparkle key={k} x={momX - 120 + k * 120} y={820 + (k % 2) * 60} r={30 * sp(t, B.momJoy + k * 0.1)} />)}
          </g>
          <rect x={0} y={0} width={1080} height={1920} fill="#FFE2A0" opacity={0.13 * lit} />
          <rect x={0} y={0} width={1080} height={1920} fill="#fff" opacity={flashL} />
        </Canvas>
      </AbsoluteFill>
      {frozen && (
        <AbsoluteFill style={{pointerEvents: 'none'}}>
          <div style={{position: 'absolute', left: 70, top: 230, display: 'flex', gap: 16, opacity: Math.floor(t * 4) % 2 ? 1 : 0.4}}>
            <div style={{width: 28, height: 80, background: '#fff', border: `5px solid ${ink}`, borderRadius: 6}} />
            <div style={{width: 28, height: 80, background: '#fff', border: `5px solid ${ink}`, borderRadius: 6}} />
          </div>
        </AbsoluteFill>
      )}
    </>
  );
};

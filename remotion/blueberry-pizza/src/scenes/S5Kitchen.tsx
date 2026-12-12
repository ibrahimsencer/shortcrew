import React from 'react';
import {AbsoluteFill} from 'remotion';
import {NOTEBOOK, PALETTE, SCENES} from '../config';
import {clamp, lerp, prog, sp, useSceneTime} from '../lib/anim';
import {HAND} from '../lib/Caption';
import {joints, KID, Kid, mixPose, Pose, POSE, walkPose, worldOf} from '../lib/Figure';
import {Icon} from '../lib/Icons';
import {BERRIES, Pizza, Steam} from '../lib/Pizza';
import {Canvas, Lamp, Sparkle, Window} from '../lib/Sets';

const SC = SCENES.kitchen;
const B = SC.beats;
const ink = PALETTE.ink;
const KX = 360;
const S = 1.5;
const PZ: [number, number] = [610, 1300];
const OVEN = {x: 770, y: 1000, w: 290, h: 250};
const OVEN_IN: [number, number] = [915, 1150];

const Notebook: React.FC<{t: number}> = ({t}) => {
  const inn = sp(t, 0.75, {damping: 14, stiffness: 130});
  const out = prog(t, SC.end - SC.start - 0.5, SC.end - SC.start - 0.1);
  if (inn <= 0.001) return null;
  const write = (at: number, dur: number) => clamp((t - at) / dur);
  const Row: React.FC<{text: string; at: number; dur: number; size: number; color: string; done?: number}> = ({text, at, dur, size, color, done}) => {
    const p = write(at, dur);
    const chk = done !== undefined ? sp(t, done, {damping: 9, stiffness: 240}) : 0;
    return (
      <div style={{display: 'flex', alignItems: 'center', gap: 18, height: size * 1.25}}>
        <div style={{position: 'relative', display: 'inline-block'}}>
          <div style={{fontFamily: HAND, fontWeight: 700, fontSize: size, color, whiteSpace: 'nowrap', paddingRight: 26, clipPath: `inset(-20px ${(1 - p) * 100}% -20px -10px)`}}>{text}</div>
          {p > 0 && p < 1 && (
            <svg style={{position: 'absolute', left: `${p * 100}%`, top: size * 0.05, transform: 'translate(-6px,-70%) rotate(-30deg)'}} width={30} height={110} viewBox="0 0 30 110">
              <rect x={4} y={0} width={22} height={80} fill="#FFC83D" stroke={ink} strokeWidth={4} />
              <path d="M 4 80 L 15 106 L 26 80 Z" fill="#F2D3A5" stroke={ink} strokeWidth={4} strokeLinejoin="round" />
              <path d="M 12 98 L 15 106 L 18 98 Z" fill={ink} />
            </svg>
          )}
        </div>
        {chk > 0 && (
          <svg width={70} height={70} viewBox="0 0 70 70" style={{transform: `scale(${chk})`}}>
            <path d="M 8 36 L 28 56 L 64 12" fill="none" stroke="#2FA84F" strokeWidth={11} strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        )}
      </div>
    );
  };
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          left: 80,
          right: 80,
          top: 150,
          height: 590,
          background: 'repeating-linear-gradient(180deg, #FFFDF6 0px, #FFFDF6 78px, #BFD8F2 78px, #BFD8F2 81px)',
          backgroundPosition: '0 28px',
          border: `6px solid ${ink}`,
          borderRadius: 22,
          boxShadow: '0 14px 0 rgba(0,0,0,0.18)',
          transform: `translateY(${(1 - inn) * -800}px) rotate(-2deg)`,
          opacity: 1 - out,
          padding: '34px 50px 0 90px',
        }}
      >
        <div style={{position: 'absolute', left: 52, top: 0, bottom: 0, width: 4, background: '#F28B8B'}} />
        {[0, 1, 2, 3, 4, 5].map((k) => (
          <div key={k} style={{position: 'absolute', left: 14, top: 40 + k * 92, width: 22, height: 22, borderRadius: 11, background: '#3B3F78', border: `4px solid ${ink}`}} />
        ))}
        <Row text={NOTEBOOK.title.text} at={NOTEBOOK.title.at} dur={0.9} size={70} color="#5B26C4" />
        {NOTEBOOK.lines.map((l) => (
          <Row key={l.text} text={l.text} at={l.at} dur={0.6} size={60} color={ink} done={l.done} />
        ))}
      </div>
    </AbsoluteFill>
  );
};

export const S5Kitchen: React.FC = () => {
  const t = useSceneTime();
  // climbing: walk in behind the counter, hop on the stool
  const walkIn = prog(t, -0.3, 0.55, (v) => v);
  const hop = prog(t, 0.6, 0.95);
  const kx = lerp(-80, KX, walkIn);
  const hipY = lerp(1500, 1350, hop) - Math.sin(hop * Math.PI) * 60;
  // actions
  const roll = t > B.roll[0] && t < B.roll[1];
  const cheese = t > B.cheese[0] && t < B.cheese[1];
  const berries = t > B.berries[0] && t < B.berries[1];
  const honey = t > B.honey[0] && t < B.honey[1];
  const ovenIn = prog(t, B.oven[0] + 0.1, B.oven[0] + 0.7);
  const ovenOut = prog(t, B.out[0] + 0.1, B.out[0] + 0.6);
  const WORK: Pose = {...POSE.stand, lean: 14, head: 10, a1: 64, e1: 30, a2: 54, e2: 34};
  let pose: Pose = t < 0.6 ? walkPose(t * 14) : mixPose(POSE.stand, WORK, prog(t, 1.2, 1.8));
  if (roll) pose = {...WORK, lean: 14 + Math.sin(t * 9) * 6, a1: 70 + Math.sin(t * 9) * 12, a2: 62 + Math.sin(t * 9) * 12};
  if (cheese) pose = {...WORK, a1: 96 + Math.sin(t * 16) * 5, e1: 20};
  if (berries) pose = {...WORK, a1: 90 + Math.sin(t * 7) * 10, e1: 16};
  if (honey) pose = {...WORK, a1: 98, e1: 6, head: 16};
  if (t > B.oven[0] && t < B.out[1]) pose = mixPose(WORK, {...POSE.reach, a1: 84, e1: 4, a2: 70, e2: 10, lean: 18}, Math.max(ovenIn * (1 - prog(t, B.oven[0] + 0.8, B.oven[0] + 1.1)), ovenOut * (1 - prog(t, B.out[1] - 0.3, B.out[1]))));
  if (t > B.out[1]) pose = mixPose(WORK, POSE.cheer, prog(t, B.out[1], B.out[1] + 0.3));
  const busy = roll || cheese || berries || honey;
  const face =
    t > B.ding - 0.05 && t < B.ding + 0.6
      ? {eyes: 'wide' as const, mouth: 'bigO' as const}
      : t > B.out[1]
        ? {eyes: 'happy' as const, mouth: 'bigSmile' as const}
        : t > B.oven[0] + 1.0
          ? {eyes: 'side' as const, mouth: 'o' as const}
          : busy
            ? {eyes: 'open' as const, mouth: 'smile' as const, look: 18}
            : {eyes: 'open' as const, mouth: 'bigSmile' as const};
  const j = joints(pose, KID);
  const W = (p: [number, number]) => worldOf(p, kx, hipY, S, 1);
  const hand1 = W(j.arm1.hand);
  const hand2 = W(j.arm2.hand);

  // pizza state
  const stage = {
    dough: lerp(0.15, 1, prog(t, B.roll[0], B.roll[1])),
    cheese: prog(t, B.cheese[0] + 0.2, B.cheese[1]),
    berries: prog(t, B.berries[0] + 0.15, B.berries[1] - 0.1, (v) => v),
    honey: prog(t, B.honey[0] + 0.2, B.honey[1] - 0.1),
    baked: prog(t, B.ding - 0.6, B.ding),
  };
  const inOven = t > B.oven[0] + 0.7 && t < B.out[0] + 0.1;
  const pzPos: [number, number] = t < B.out[0] ? [lerp(PZ[0], OVEN_IN[0], ovenIn), lerp(PZ[1], OVEN_IN[1], ovenIn)] : [lerp(OVEN_IN[0], PZ[0], ovenOut), lerp(OVEN_IN[1], PZ[1], ovenOut)];
  const pzScale = t < B.out[0] ? lerp(1, 0.55, ovenIn) : lerp(0.55, 1, ovenOut);
  const doorOpen = t < B.oven[0] ? 0 : t < B.out[0] ? 1 - prog(t, B.oven[0] + 0.7, B.oven[0] + 0.85) : 1;
  const doorShow = t > B.oven[0] && t < B.oven[0] + 0.85 ? 1 : t > B.out[0] ? 1 : 0;
  const ovenGlow = t > B.oven[0] + 0.8 && t < B.ding + 0.2 ? 0.7 + 0.3 * Math.sin(t * 8) : 0;
  const timerA = t > B.oven[0] + 0.8 ? -((t - B.oven[0] - 0.8) / (B.ding - B.oven[0] - 0.8)) * 300 : 0;
  const dingS = t > B.ding && t < B.ding + 0.8 ? sp(t, B.ding, {damping: 8, stiffness: 260}) * (1 - prog(t, B.ding + 0.6, B.ding + 0.8)) : 0;
  const hatOn = sp(t, 0.85, {damping: 10, stiffness: 200});

  const pizzaEl = (
    <g transform={`translate(${pzPos[0]} ${pzPos[1]}) scale(${pzScale})`}>
      <ellipse cx={0} cy={10} rx={200} ry={100} fill="#C98B4F" stroke={ink} strokeWidth={6} />
      <Pizza r={160} persp={0.5} stage={stage} id="k5" />
      {t > B.out[0] + 0.3 && (
        <g transform="translate(0 -60)">
          <Steam t={t} w={200} />
        </g>
      )}
    </g>
  );

  return (
    <>
      <Canvas bg="#F7E1B5">
        <rect x={0} y={0} width={1080} height={1200} fill="#F7E1B5" />
        {[0, 1, 2, 3, 4, 5, 6].map((k) => (
          <rect key={k} x={0} y={760 + k * 64} width={1080} height={4} fill="#EFD29C" />
        ))}
        <Window x={70} y={780} w={230} h={260} top="#141838" bottom="#2E3A7A" id="w5">
          <circle cx={240} cy={850} r={34} fill="#FFF3C4" />
        </Window>
        <Lamp x={560} y={760} cone={700} />
        {/* toaster oven (back of the counter) */}
        <g stroke={ink} strokeWidth={6} strokeLinejoin="round">
          <rect x={OVEN.x} y={OVEN.y} width={OVEN.w} height={OVEN.h} rx={22} fill="#E8433A" />
          <rect x={OVEN.x + 24} y={OVEN.y + 40} width={190} height={170} rx={14} fill={ovenGlow > 0 ? '#FFB347' : '#3A2A2A'} />
          <circle cx={OVEN.x + 252} cy={OVEN.y + 80} r={20} fill="#fff" />
          <path d={`M ${OVEN.x + 252} ${OVEN.y + 80} l ${Math.sin((timerA * Math.PI) / 180) * 16} ${-Math.cos((timerA * Math.PI) / 180) * 16}`} strokeWidth={5} />
          <circle cx={OVEN.x + 252} cy={OVEN.y + 150} r={14} fill="#fff" />
        </g>
        {ovenGlow > 0 && <rect x={OVEN.x + 24} y={OVEN.y + 40} width={190} height={170} rx={14} fill="#FFD36B" opacity={ovenGlow * 0.5} filter="url(#softBlur)" />}
        {inOven && (
          <g transform={`translate(${OVEN.x + 119} ${OVEN.y + 170}) scale(0.45)`}>
            <Pizza r={160} persp={0.45} stage={stage} id="k5o" />
          </g>
        )}
        {dingS > 0 && (
          <g transform={`translate(${OVEN.x + 150} ${OVEN.y - 70}) scale(${dingS})`}>
            {[-1, 0, 1].map((k) => (
              <path key={k} d={`M ${k * 50} -10 l ${k * 22} -26`} stroke={ink} strokeWidth={8} strokeLinecap="round" />
            ))}
            <path d="M -40 10 Q -40 -40 0 -40 Q 40 -40 40 10 L 50 20 L -50 20 Z" fill={PALETTE.gold} stroke={ink} strokeWidth={6} strokeLinejoin="round" />
            <circle cx={0} cy={30} r={9} fill={ink} />
          </g>
        )}
        {/* the kid, behind the counter */}
        <Kid x={kx} y={hipY} s={S} pose={pose} face={face} hat={hatOn > 0.02 ? 'chef' : null} noBag />
        {/* counter: surface + front */}
        <path d="M -20 1200 L 1100 1200 L 1100 1400 L -20 1400 Z" fill="#F3EBDD" stroke={ink} strokeWidth={6} />
        <rect x={-20} y={1400} width={1120} height={540} fill="#C98B4F" stroke={ink} strokeWidth={6} />
        {[0, 1, 2].map((k) => (
          <g key={k}>
            <rect x={40 + k * 350} y={1450} width={300} height={380} rx={14} fill="#D9A066" stroke={ink} strokeWidth={5} />
            <rect x={160 + k * 350} y={1480} width={60} height={14} rx={7} fill={ink} />
          </g>
        ))}
        {/* oven door (open = folded down over the counter) */}
        {doorShow > 0 && doorOpen > 0.05 && (
          <path d={`M ${OVEN.x + 10} ${OVEN.y + OVEN.h - 6} L ${OVEN.x + 240} ${OVEN.y + OVEN.h - 6} L ${OVEN.x + 240} ${OVEN.y + OVEN.h - 6 + 90 * doorOpen} L ${OVEN.x + 10} ${OVEN.y + OVEN.h - 6 + 90 * doorOpen} Z`} fill="#C9372D" stroke={ink} strokeWidth={5} />
        )}
        {!inOven && pizzaEl}
        {/* honey jar on the counter */}
        {!honey && (
          <g transform="translate(150 1290) scale(0.9)">
            <Icon kind="honey" />
          </g>
        )}
        <g transform="translate(250 1300) scale(0.75)">
          <Icon kind="blueberry" />
        </g>
        {/* arms over the counter (while working) */}
        {t > 0.6 && t < B.out[1] && <g stroke={ink} strokeWidth={9 * S} strokeLinecap="round" strokeLinejoin="round" fill="none">
          <path d={`M ${W(j.sh)[0]} ${W(j.sh)[1]} L ${W(j.arm2.el)[0]} ${W(j.arm2.el)[1]} L ${hand2[0]} ${hand2[1]}`} />
          <path d={`M ${W(j.sh)[0]} ${W(j.sh)[1]} L ${W(j.arm1.el)[0]} ${W(j.arm1.el)[1]} L ${hand1[0]} ${hand1[1]}`} />
        </g>}
        {t > 0.6 && t < B.out[1] && (
          <g>
            <circle cx={hand1[0]} cy={hand1[1]} r={8 * S} fill={ink} />
            <circle cx={hand2[0]} cy={hand2[1]} r={8 * S} fill={ink} />
          </g>
        )}
        {roll && (
          <g>
            <rect x={Math.min(hand1[0], hand2[0]) - 50} y={(hand1[1] + hand2[1]) / 2 - 14} width={Math.abs(hand1[0] - hand2[0]) + 100} height={28} rx={14} fill="#E9C9A0" stroke={ink} strokeWidth={5} />
          </g>
        )}
        {cheese &&
          [0, 1, 2, 3, 4, 5].map((k) => {
            const u = ((t * 2.2 + k / 6) % 1);
            return <rect key={k} x={hand1[0] - 20 + k * 8 + Math.sin(k * 3) * 30} y={hand1[1] + 10 + u * 120} width={8} height={18} rx={3} fill="#FFFBEA" stroke={ink} strokeWidth={2} opacity={1 - u} />;
          })}
        {berries && (() => {
          const n = Math.round(BERRIES.length * stage.berries);
          const target = BERRIES[Math.min(n, BERRIES.length - 1)];
          const u = (t * 7.5) % 1;
          return <circle cx={lerp(hand1[0], PZ[0] + target[0] * 160, u)} cy={lerp(hand1[1], PZ[1] + target[1] * 80, u * u)} r={13} fill={PALETTE.berry} stroke={ink} strokeWidth={3} />;
        })()}
        {honey && (
          <g transform={`translate(${hand1[0]} ${hand1[1] - 20}) rotate(110)`}>
            <g transform="scale(0.9)">
              <Icon kind="honey" />
            </g>
          </g>
        )}
        {honey && <path d={`M ${hand1[0] + 30} ${hand1[1] + 10} Q ${hand1[0] + 40} ${hand1[1] + 60} ${PZ[0] + Math.sin(t * 6) * 80} ${PZ[1] - 10}`} stroke={PALETTE.honey} strokeWidth={8} fill="none" strokeLinecap="round" />}
        {t > B.out[1] - 0.2 &&
          [0, 1, 2, 3].map((k) => <Sparkle key={k} x={PZ[0] + Math.cos(t + k * 1.6) * 260} y={PZ[1] - 120 + Math.sin(t + k * 1.6) * 90} r={24 * (0.6 + 0.4 * Math.sin(t * 6 + k))} />)}
      </Canvas>
      <Notebook t={t} />
    </>
  );
};

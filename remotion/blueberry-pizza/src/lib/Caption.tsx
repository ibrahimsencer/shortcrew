import React from 'react';
import {AbsoluteFill, interpolate} from 'remotion';
import {Caption as Cap, PALETTE} from '../config';
import {clamp, sp} from './anim';

export const FONT = "'Nunito', 'Noto Sans', sans-serif";
export const HAND = "'Caveat', 'Nunito', cursive";

/** Caption card, top-safe area (Reels/Shorts UI covers the bottom). */
export const CaptionCard: React.FC<{cap: Cap; t: number; end: number; dark?: boolean}> = ({cap, t, end, dark}) => {
  if (t < cap.at) return null;
  const until = cap.until ?? end;
  const inn = sp(t, cap.at, {damping: 13, stiffness: 160});
  const out = clamp((t - (until - 0.25)) / 0.25);
  const opacity = clamp(inn * 1.4) * (1 - out);
  if (opacity <= 0) return null;
  const top = cap.top ?? 200;
  if (cap.kind === 'stamp') {
    const s = interpolate(inn, [0, 1], [2.2, 1]);
    return (
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <div style={{position: 'absolute', left: 0, right: 0, top, display: 'flex', justifyContent: 'center'}}>
          <div
            style={{
              fontFamily: FONT,
              fontWeight: 900,
              fontSize: 64,
              letterSpacing: 4,
              color: '#E23A2E',
              border: '8px solid #E23A2E',
              borderRadius: 18,
              padding: '10px 34px',
              background: 'rgba(255,255,255,0.75)',
              transform: `rotate(-6deg) scale(${s})`,
              opacity,
            }}
          >
            {cap.text}
          </div>
        </div>
      </AbsoluteFill>
    );
  }
  const y = interpolate(inn, [0, 1], [40, 0]);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 0, right: 0, top, display: 'flex', justifyContent: 'center'}}>
        <div
          style={{
            maxWidth: 980,
            padding: '22px 40px',
            background: dark ? '#1E2142' : '#FFFFFF',
            border: `5px solid ${dark ? '#F4E9D0' : PALETTE.ink}`,
            borderRadius: 34,
            boxShadow: '0 10px 0 rgba(26,26,26,0.18)',
            transform: `translateY(${y}px) scale(${0.9 + 0.1 * inn})`,
            opacity,
            fontFamily: FONT,
            fontWeight: 800,
            fontSize: 58,
            lineHeight: 1.15,
            color: dark ? '#FBF6EC' : PALETTE.ink,
            textAlign: 'center',
            whiteSpace: 'pre-line',
          }}
        >
          {cap.text}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const Captions: React.FC<{caps: Cap[]; t: number; end: number; dark?: boolean}> = ({caps, t, end, dark}) => (
  <>
    {caps.map((c, k) => (
      <CaptionCard key={k} cap={c} t={t} end={end} dark={dark} />
    ))}
  </>
);

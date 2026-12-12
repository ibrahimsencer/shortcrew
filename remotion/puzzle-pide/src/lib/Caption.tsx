import React from 'react';
import {AbsoluteFill, interpolate} from 'remotion';
import {Caption as Cap, PALETTE, PIECES} from '../config';
import {clamp, sp} from './anim';
import {PieceBadge} from './Puzzle';

export const FONT = "'Nunito', 'Noto Sans', sans-serif";

/** Caption card, top-safe area (Reels/Shorts UI covers the bottom). */
export const CaptionCard: React.FC<{cap: Cap; t: number; end: number; top?: number}> = ({cap, t, end, top = 210}) => {
  if (t < cap.at) return null;
  const until = cap.until ?? end;
  const inn = sp(t, cap.at, {damping: 15, stiffness: 140});
  const out = clamp((t - (until - 0.3)) / 0.3);
  const opacity = clamp(inn * 1.4) * (1 - out);
  const y = interpolate(inn, [0, 1], [40, 0]);
  const piece = cap.piece !== undefined ? PIECES[cap.piece] : null;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 0, right: 0, top, display: 'flex', justifyContent: 'center'}}>
        <div
          style={{
            maxWidth: 1000,
            display: 'flex',
            alignItems: 'center',
            gap: 22,
            padding: '24px 36px',
            background: '#FFFFFF',
            border: `5px solid ${PALETTE.ink}`,
            borderRadius: 34,
            boxShadow: '0 10px 0 rgba(26,26,26,0.14)',
            transform: `translateY(${y}px) scale(${0.92 + 0.08 * inn})`,
            opacity,
          }}
        >
          {cap.piece !== undefined && <PieceBadge i={cap.piece} size={78} />}
          <div
            style={{
              fontFamily: FONT,
              fontWeight: 800,
              fontSize: 56,
              lineHeight: 1.16,
              color: PALETTE.ink,
              textAlign: cap.piece !== undefined ? 'left' : 'center',
              whiteSpace: 'pre-line',
            }}
          >
            {cap.prefix && <span style={{color: piece?.dark ?? PALETTE.ink, fontWeight: 900}}>{cap.prefix} </span>}
            {cap.text}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

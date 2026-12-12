import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import '@fontsource/nunito/800.css';
import '@fontsource/nunito/900.css';
import '@fontsource/caveat/700.css';
import {AMBIENCE, bagCount, collectTime, COLLECTS, Cue, FLIGHT_S, FPS, MUSIC, PALETTE, SCENE_ORDER, SCENES, SceneKey, SFX, SILENCE, XFADE_S} from './config';
import {clamp, SceneLead, sp} from './lib/anim';
import {FONT} from './lib/Caption';
import {BagShape} from './lib/Figure';
import {S0Open} from './scenes/S0Open';
import {S1Breakfast} from './scenes/S1Breakfast';
import {S2Street} from './scenes/S2Street';
import {S3Park} from './scenes/S3Park';
import {S4Night} from './scenes/S4Night';
import {S5Kitchen} from './scenes/S5Kitchen';
import {S6Taste} from './scenes/S6Taste';
import {S7End} from './scenes/S7End';

const COMPONENTS: Record<SceneKey, React.FC> = {
  open: S0Open,
  breakfast: S1Breakfast,
  street: S2Street,
  park: S3Park,
  night: S4Night,
  kitchen: S5Kitchen,
  taste: S6Taste,
  end: S7End,
};

/** Wait for the fonts (incl. the latin-ext subset with ş ğ ı İ) before any frame is captured. */
const useFonts = () => {
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const sample = 'ŞşĞğİıÖöÜüÇç Aa';
    Promise.all([document.fonts.load('800 60px Nunito', sample), document.fonts.load('900 60px Nunito', sample), document.fonts.load('700 60px Caveat', sample)])
      .then(() => document.fonts.ready)
      .then(() => continueRender(handle))
      .catch(() => continueRender(handle));
  }, [handle]);
};

const FadeIn: React.FC<{children: React.ReactNode; enabled: boolean}> = ({children, enabled}) => {
  const frame = useCurrentFrame();
  const o = enabled ? interpolate(frame, [0, XFADE_S * FPS], [0, 1], {extrapolateRight: 'clamp'}) : 1;
  return <AbsoluteFill style={{opacity: o}}>{children}</AbsoluteFill>;
};

const End: React.FC = () => {
  const frame = useCurrentFrame();
  const [a, b] = SCENES.end.beats.fadeOut;
  const o = interpolate(frame, [a * FPS, b * FPS], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <AbsoluteFill style={{background: '#000', opacity: o}} />;
};

/** Bag counter (top right): bumps on every piece that lands in the bag. */
const Hud: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const first = collectTime(0) + FLIGHT_S;
  const gone = SCENES.night.start + SCENES.night.beats.dump;
  if (t < first - 0.05 || t > gone + 0.5) return null;
  const n = bagCount(t);
  const last = Math.max(...COLLECTS.map((_, k) => collectTime(k) + FLIGHT_S).filter((x) => x <= t), first);
  const bump = t - last < 0.5 ? Math.sin(clamp((t - last) / 0.5) * Math.PI) * (1 - (t - last) / 0.5) : 0;
  const inn = sp(t, first - 0.05, {damping: 12, stiffness: 160});
  const out = clamp((t - gone) / 0.5);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          right: 44,
          top: 410,
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          padding: '8px 26px 8px 14px',
          background: '#fff',
          border: `5px solid ${PALETTE.ink}`,
          borderRadius: 40,
          boxShadow: '0 7px 0 rgba(0,0,0,0.16)',
          transform: `scale(${inn * (1 + 0.28 * bump)})`,
          transformOrigin: '100% 50%',
          opacity: 1 - out,
        }}
      >
        <svg width={64} height={74} viewBox="-42 -64 84 112">
          <BagShape />
        </svg>
        <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 60, color: PALETTE.ink, minWidth: 66, textAlign: 'center'}}>{n}</div>
      </div>
    </AbsoluteFill>
  );
};

const silenceGain = (t: number) => {
  let g = 1;
  for (const [a, b] of SILENCE) {
    const r = 0.06;
    if (t > a - r && t < b + r) g = Math.min(g, t < a ? (a - t) / r : t > b ? (t - b) / r : 0);
  }
  return g;
};

const cueStart = (c: Cue) => SCENES[c.scene].start + c.at;

export const Video: React.FC<{music: boolean}> = ({music}) => {
  useFonts();
  return (
    <AbsoluteFill style={{background: PALETTE.paper}}>
      {SCENE_ORDER.map((key, i) => {
        const sc = SCENES[key];
        const lead = i === 0 ? 0 : XFADE_S;
        const from = Math.round((sc.start - lead) * FPS);
        const dur = Math.round((sc.end - sc.start + lead) * FPS);
        const Comp = COMPONENTS[key];
        return (
          <Sequence key={key} from={from} durationInFrames={dur} name={key}>
            <SceneLead.Provider value={lead}>
              <FadeIn enabled={i > 0}>
                <Comp />
              </FadeIn>
            </SceneLead.Provider>
          </Sequence>
        );
      })}
      <Hud />
      <End />
      {SFX.map((c, k) => (
        <Sequence key={`sfx${k}`} from={Math.round(cueStart(c) * FPS)} durationInFrames={Math.round((c.len ?? 6) * FPS)} name={`sfx ${c.sfx}`} layout="none">
          <Audio src={staticFile(`sfx/${c.sfx}.wav`)} volume={c.vol ?? 0.6} />
        </Sequence>
      ))}
      {AMBIENCE.map((c, k) => {
        const len = c.len ?? 5;
        return (
          <Sequence key={`amb${k}`} from={Math.round(cueStart(c) * FPS)} durationInFrames={Math.round(len * FPS)} name={`amb ${c.sfx}`} layout="none">
            <Audio
              src={staticFile(`sfx/${c.sfx}.wav`)}
              volume={(f) => (c.vol ?? 0.5) * clamp(f / (0.5 * FPS)) * clamp((len * FPS - f) / (0.5 * FPS))}
            />
          </Sequence>
        );
      })}
      {music &&
        MUSIC.map((m, k) => {
          const len = m.to - m.from;
          return (
            <Sequence key={`mus${k}`} from={Math.round(m.from * FPS)} durationInFrames={Math.round(len * FPS)} name={`music ${m.src}`} layout="none">
              <Audio
                src={staticFile(m.src)}
                startFrom={Math.round((m.offset ?? 0) * FPS)}
                volume={(f) => {
                  const fi = (m.fadeIn ?? 0.3) * FPS;
                  const fo = (m.fadeOut ?? 0.3) * FPS;
                  return m.vol * clamp(f / fi) * clamp((len * FPS - f) / fo) * silenceGain(m.from + f / FPS);
                }}
              />
            </Sequence>
          );
        })}
    </AbsoluteFill>
  );
};

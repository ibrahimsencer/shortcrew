import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import '@fontsource/nunito/800.css';
import '@fontsource/nunito/900.css';
import '@fontsource/caveat/700.css';
import {FPS, MUSIC, PALETTE, SCENE_ORDER, SCENES, SceneKey, SFX, XFADE_S} from './config';
import {SceneLead} from './lib/anim';
import {S1Morning} from './scenes/S1Morning';
import {S2Mother} from './scenes/S2Mother';
import {S3School} from './scenes/S3School';
import {S4Market} from './scenes/S4Market';
import {S5Crossing} from './scenes/S5Crossing';
import {S6Meditation} from './scenes/S6Meditation';
import {S7Practice} from './scenes/S7Practice';
import {S8Closing} from './scenes/S8Closing';

const COMPONENTS: Record<SceneKey, React.FC> = {
  morning: S1Morning,
  mother: S2Mother,
  school: S3School,
  market: S4Market,
  crossing: S5Crossing,
  meditation: S6Meditation,
  practice: S7Practice,
  closing: S8Closing,
};

/** Wait for the fonts (incl. the latin-ext subset with ş ğ ı İ) before any frame is captured. */
const useFonts = () => {
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const sample = 'ŞşĞğİıÖöÜüÇç Aa';
    Promise.all([
      document.fonts.load(`800 60px Nunito`, sample),
      document.fonts.load(`900 60px Nunito`, sample),
      document.fonts.load(`700 60px Caveat`, sample),
    ])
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
  const [a, b] = SCENES.closing.beats.fadeOut;
  const o = interpolate(frame, [a * FPS, b * FPS], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <AbsoluteFill style={{background: '#000', opacity: o}} />;
};

export const Video: React.FC<{music: boolean}> = ({music}) => {
  useFonts();
  const med = SCENES.meditation;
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
      <End />
      {SFX.map((c, k) => (
        <Sequence key={`sfx${k}`} from={Math.round((SCENES[c.scene].start + c.at) * FPS)} durationInFrames={7 * FPS} name={`sfx ${c.sfx}`} layout="none">
          <Audio src={staticFile(`sfx/${c.sfx}.wav`)} volume={c.vol ?? 1} />
        </Sequence>
      ))}
      {music && (
        <Audio
          src={staticFile(MUSIC.src)}
          volume={(f) =>
            MUSIC.volume *
            interpolate(f / FPS, [med.start, med.start + 2, med.end - 1, med.end + 1], [1, MUSIC.meditationBoost, MUSIC.meditationBoost, 1], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            })
          }
        />
      )}
    </AbsoluteFill>
  );
};

import {createContext, useContext} from 'react';
import {Easing, interpolate, spring, useCurrentFrame} from 'remotion';
import {FPS} from '../config';

export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const easeInOut = Easing.bezier(0.45, 0, 0.55, 1);
export const easeOut = Easing.bezier(0.22, 1, 0.36, 1);

/** 0→1 between two scene seconds, eased. */
export const prog = (t: number, a: number, b: number, easing = easeInOut) =>
  interpolate(t, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing});

/** spring that starts at scene second `at` (0 before). */
export const sp = (t: number, at: number, cfg: {damping?: number; stiffness?: number; mass?: number} = {}) =>
  spring({
    frame: Math.round((t - at) * FPS),
    fps: FPS,
    config: {damping: 14, stiffness: 120, mass: 0.8, ...cfg},
  });

/** smooth window: rises over `r` s from a, falls over `r` s to b. */
export const win = (t: number, a: number, b: number, r = 0.3) =>
  Math.min(prog(t, a, a + r), 1 - prog(t, b - r, b));

// Scene time: each scene Sequence starts XFADE early; context carries that lead.
export const SceneLead = createContext(0);
export const useSceneTime = () => {
  const frame = useCurrentFrame();
  const lead = useContext(SceneLead);
  return frame / FPS - lead;
};

export const wobble = (t: number, speed: number, seed: number) =>
  Math.sin(t * speed + seed * 12.9898) * 0.6 + Math.sin(t * speed * 1.7 + seed * 4.1) * 0.4;

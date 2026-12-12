import React from 'react';
import {Composition} from 'remotion';
import {DURATION_S, FPS, HEIGHT, WIDTH} from './config';
import {Video} from './Video';

export const Root: React.FC = () => (
  <Composition
    id="PuzzlePide"
    component={Video}
    durationInFrames={DURATION_S * FPS}
    fps={FPS}
    width={WIDTH}
    height={HEIGHT}
    defaultProps={{music: true}}
  />
);

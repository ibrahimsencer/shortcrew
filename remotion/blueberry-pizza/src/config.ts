// ─────────────────────────────────────────────────────────────────────────────
//  TEK DÜZENLEME NOKTASI: renkler, parçalar, metinler, zamanlar, sesler, müzik.
//  Sahne içi zamanlar (beats, at) o sahnenin başından sayılır (saniye).
//  Bir sahneyi kaydırınca/uzatınca sesleri ve parça sayacı da birlikte kayar.
// ─────────────────────────────────────────────────────────────────────────────

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const XFADE_S = 0.3;

export const PALETTE = {
  paper: '#FBF6EC',
  ink: '#2A211D',
  gold: '#FFC83D',
  dough: '#FFF0D4',
  crust: '#E9A752',
  cheese: '#FFF6DE',
  berry: '#3D3FA6',
  berryLight: '#7E86F0',
  honey: '#F5B21B',
  bag: '#FFB703',
  bagDark: '#D98E00',
  wood: '#C98B4F',
  woodDark: '#9B6A3C',
};

// ── Puzzle parçaları ─────────────────────────────────────────────────────────
// need: true → akşam birleşen 4 parça (grid = 2x2'deki yeri). Diğerleri uymaz.
export type IconKind =
  | 'honey' | 'dough' | 'blueberry' | 'cloud'
  | 'cat' | 'dog' | 'bus' | 'boat' | 'ball' | 'butterfly' | 'kite' | 'flower' | 'bird' | 'snail';
export type Sides = {top: number; right: number; bottom: number; left: number};
export type PieceDef = {id: IconKind; color: string; dark: string; need: boolean; grid?: [number, number]; sides?: Sides};

export const PIECES: Record<IconKind, PieceDef> = {
  honey: {id: 'honey', color: '#FFC21A', dark: '#B07F00', need: true, grid: [0, 0]},
  dough: {id: 'dough', color: '#FF8A1F', dark: '#C25A00', need: true, grid: [0, 1]},
  blueberry: {id: 'blueberry', color: '#8E4DFF', dark: '#5B26C4', need: true, grid: [1, 0]},
  cloud: {id: 'cloud', color: '#2F8CFF', dark: '#1859B8', need: true, grid: [1, 1]},
  cat: {id: 'cat', color: '#FF7A59', dark: '#C2452A', need: false, sides: {top: 1, right: -1, bottom: 1, left: 0}},
  dog: {id: 'dog', color: '#19B5A5', dark: '#0E7D72', need: false, sides: {top: -1, right: 1, bottom: 0, left: 1}},
  bus: {id: 'bus', color: '#E8433A', dark: '#A8261F', need: false, sides: {top: 0, right: 1, bottom: 1, left: -1}},
  boat: {id: 'boat', color: '#5BC0EB', dark: '#2A86AE', need: false, sides: {top: 1, right: 1, bottom: -1, left: 1}},
  ball: {id: 'ball', color: '#3DBE5B', dark: '#23853C', need: false, sides: {top: -1, right: -1, bottom: 1, left: 1}},
  butterfly: {id: 'butterfly', color: '#FF6FB5', dark: '#C23C80', need: false, sides: {top: 1, right: 0, bottom: -1, left: -1}},
  kite: {id: 'kite', color: '#A3D930', dark: '#6C9A10', need: false, sides: {top: 1, right: 1, bottom: 1, left: 1}},
  flower: {id: 'flower', color: '#E040C8', dark: '#9E1F8A', need: false, sides: {top: -1, right: 1, bottom: 0, left: 1}},
  bird: {id: 'bird', color: '#2EC4E8', dark: '#1689A6', need: false, sides: {top: 1, right: -1, bottom: -1, left: 1}},
  snail: {id: 'snail', color: '#B5835A', dark: '#7D5532', need: false, sides: {top: 0, right: -1, bottom: 1, left: 1}},
};

export type SceneKey = 'open' | 'breakfast' | 'street' | 'park' | 'night' | 'kitchen' | 'taste' | 'end';
export const SCENE_ORDER: SceneKey[] = ['open', 'breakfast', 'street', 'park', 'night', 'kitchen', 'taste', 'end'];

export type Caption = {text: string; at: number; until?: number; top?: number; kind?: 'stamp'};

export const SCENES: Record<SceneKey, {start: number; end: number; captions: Caption[]; beats: Record<string, any>}> = {
  // 0 — sondan başla: mor pizzayı ısırır, sonra film geri sarılır
  open: {
    start: 0,
    end: 4.5,
    captions: [{text: 'How did it all start?', at: 1.3, until: 3.0}],
    beats: {bite: 0.8, rewind: 3.0, flash: 4.2},
  },
  // 1 — kahvaltı: dede peynire bal sürer (✓), pencerede kedi esner (✗)
  breakfast: {
    start: 4.5,
    end: 9.5,
    captions: [
      {text: 'MORNING · 8:00', at: 0.1, until: 1.9, kind: 'stamp'},
      {text: 'Everything he notices\nbecomes a piece.', at: 2.2},
    ],
    beats: {honeySpread: [0.3, 1.5], notice1: 1.5, cat: 2.6, notice2: 3.0, standUp: 4.3},
  },
  // 2 — sokak: köpek (✗), otobüs 42 (✗), pizzacı hamur çevirir (✓), su birikintisi (✗)
  street: {
    start: 9.5,
    end: 17.5,
    captions: [{text: 'Useful? No idea.\nHe keeps it anyway.', at: 0.5, until: 3.4}],
    beats: {},
  },
  // 3 — park: yaban mersini (✓), top (✗), kelebek (✗), pizza bulutu (✓) + hızlı montaj
  park: {
    start: 17.5,
    end: 25.5,
    captions: [{text: 'Evening.\n14 pieces in the bag.', at: 6.85}],
    beats: {pick: [0.2, 1.9], ball: [2.0, 3.0], butterfly: [3.0, 4.0], lie: 4.0, cloudMorph: [4.4, 5.2], sunset: [5.3, 7.3]},
  },
  // 4 — gece: çantayı boşaltır, çoğu uymaz, sadece 4'ü birleşir, pizza gözünde canlanır
  night: {
    start: 25.5,
    end: 39,
    captions: [
      {text: 'Do they all fit?', at: 1.3, until: 4.6},
      {text: 'Only the right ones\nclicked.', at: 8.2, until: 10.6},
      {text: 'He could almost taste it.', at: 10.9},
    ],
    beats: {unzip: 0.2, dump: 0.7, tries: [1.8, 4.4], giveUp: 4.6, glow: 5.6, riser: [5.6, 7.7], click: 7.95, imagine: 9.0, jump: 12.0},
  },
  // 5 — mutfak: yaparken deftere yazar
  kitchen: {
    start: 39,
    end: 53,
    captions: [],
    beats: {climb: [0.0, 1.0], title: 1.0, roll: [2.3, 4.0], cheese: [4.3, 5.9], berries: [6.2, 8.2], honey: [8.5, 9.9], oven: [10.2, 12.2], ding: 12.0, out: [12.4, 13.4]},
  },
  // 6 — tadım: ısırır… donar… bayılır. Annesi önce şüpheli, sonra o da bayılır
  taste: {
    start: 53,
    end: 61,
    captions: [],
    beats: {bite: 0.4, freeze: [1.0, 2.0], joy: 2.0, wide: 3.4, light: 3.5, mom: 3.7, offer: 4.9, momBite: 5.5, momJoy: 6.4},
  },
  // 7 — kapanış
  end: {
    start: 61,
    end: 65,
    captions: [],
    beats: {lines: [0.4, 1.2], ask: 2.0, fadeOut: [64.1, 65]}, // fadeOut mutlak saniye
  },
};
export const DURATION_S = SCENES.end.end;

// On-screen words that are not captions
export const LABELS = {rewind: 'REWIND', pizzeria: 'PIZZA'};
export const END_LINES = {a: 'Not everything fits.', b: 'The right pieces do.', ask: 'What did you notice today?'};

// Mutfakta deftere yazılanlar (sahne içi saniye)
export const NOTEBOOK = {
  title: {text: 'BLUEBERRY PIZZA', at: 1.0},
  lines: [
    {text: '1. Dough', at: 2.0, done: 4.0},
    {text: '2. Cheese', at: 4.1, done: 5.9},
    {text: '3. Blueberries', at: 6.0, done: 8.2},
    {text: '4. A drizzle of honey', at: 8.3, done: 9.9},
    {text: '5. Oven: 12 min', at: 10.0, done: 12.0},
  ],
};

// ── Toplanan parçalar: hangi sahnede, ne zaman çıkıyor (uçuş 0.7 sn) ────────
export const FLIGHT_S = 0.7;
export const COLLECTS: {id: IconKind; scene: SceneKey; at: number}[] = [
  {id: 'honey', scene: 'breakfast', at: 1.7},
  {id: 'cat', scene: 'breakfast', at: 3.2},
  {id: 'dog', scene: 'street', at: 1.3},
  {id: 'bus', scene: 'street', at: 2.9},
  {id: 'dough', scene: 'street', at: 5.0},
  {id: 'boat', scene: 'street', at: 7.0},
  {id: 'blueberry', scene: 'park', at: 1.3},
  {id: 'ball', scene: 'park', at: 2.4},
  {id: 'butterfly', scene: 'park', at: 3.4},
  {id: 'cloud', scene: 'park', at: 5.2},
  {id: 'kite', scene: 'park', at: 5.5},
  {id: 'flower', scene: 'park', at: 5.75},
  {id: 'bird', scene: 'park', at: 6.0},
  {id: 'snail', scene: 'park', at: 6.25},
];
export const collectTime = (k: number) => SCENES[COLLECTS[k].scene].start + COLLECTS[k].at;
/** pieces in the bag at global second t */
export const bagCount = (t: number) => COLLECTS.filter((_, k) => collectTime(k) + FLIGHT_S <= t).length;

// ── Müzik (shortcrew/music, MIT). Yoksa sessiz render: scripts/make_music.sh ──
export type MusicCue = {src: string; from: number; to: number; offset?: number; vol: number; fadeIn?: number; fadeOut?: number};
export const MUSIC: MusicCue[] = [
  {src: 'music/playful.m4a', from: 4.3, to: 25.6, offset: 0, vol: 0.5, fadeIn: 0.6, fadeOut: 1.2},
  {src: 'music/tension.m4a', from: 25.5, to: 33.1, offset: 2, vol: 0.45, fadeIn: 1.0, fadeOut: 0.6},
  {src: 'music/dreamy.m4a', from: 33.4, to: 39.4, offset: 0, vol: 0.5, fadeIn: 0.3, fadeOut: 0.8},
  {src: 'music/groove.m4a', from: 39.0, to: 54.0, offset: 0, vol: 0.42, fadeIn: 0.5, fadeOut: 0.15},
  {src: 'music/playful.m4a', from: 55.0, to: 65.0, offset: 22, vol: 0.5, fadeIn: 0.2, fadeOut: 1.8},
];

// ── Ses efektleri (scripts/make_sfx.py, numpy ile sentez) ─────────────────────
export type Cue = {scene: SceneKey; at: number; sfx: string; vol?: number; len?: number};

const steps = (scene: SceneKey, from: number, to: number, every = 0.27, vol = 0.45): Cue[] => {
  const out: Cue[] = [];
  for (let t = from, k = 0; t < to; t += every, k++) out.push({scene, at: t, sfx: `step${k % 3}`, vol});
  return out;
};

const collectCues = (): Cue[] =>
  COLLECTS.flatMap((c, k) => [
    {scene: c.scene, at: c.at, sfx: 'pop', vol: 0.55},
    {scene: c.scene, at: c.at + 0.08, sfx: 'whoosh_s', vol: 0.35},
    {scene: c.scene, at: c.at + FLIGHT_S, sfx: `collect${k}`, vol: 0.6},
  ]);

export const AMBIENCE: Cue[] = [
  {scene: 'breakfast', at: 0, sfx: 'amb_morning', vol: 0.55, len: 5.3},
  {scene: 'street', at: 0, sfx: 'amb_street', vol: 0.6, len: 8.3},
  {scene: 'park', at: 0, sfx: 'amb_park', vol: 0.6, len: 8.3},
  {scene: 'night', at: 0, sfx: 'amb_night', vol: 0.5, len: 13.8},
  {scene: 'kitchen', at: 0, sfx: 'amb_kitchen', vol: 0.45, len: 14.3},
  {scene: 'taste', at: 3.5, sfx: 'amb_kitchen', vol: 0.4, len: 4.5},
];

export const SFX: Cue[] = [
  ...collectCues(),
  // 0 açılış
  {scene: 'open', at: 0.1, sfx: 'amb_kitchen', vol: 0.35, len: 3.0},
  {scene: 'open', at: 0.8, sfx: 'bite', vol: 0.9},
  {scene: 'open', at: 1.2, sfx: 'chew', vol: 0.6},
  {scene: 'open', at: 1.3, sfx: 'sparkle', vol: 0.5},
  {scene: 'open', at: 3.0, sfx: 'rewind', vol: 0.75},
  {scene: 'open', at: 4.15, sfx: 'flash', vol: 0.6},
  // 1 kahvaltı
  {scene: 'breakfast', at: 0.35, sfx: 'spread', vol: 0.5},
  {scene: 'breakfast', at: 1.0, sfx: 'spread', vol: 0.5},
  {scene: 'breakfast', at: 1.45, sfx: 'notice', vol: 0.6},
  {scene: 'breakfast', at: 2.6, sfx: 'meow', vol: 0.45},
  {scene: 'breakfast', at: 2.95, sfx: 'notice', vol: 0.55},
  {scene: 'breakfast', at: 4.3, sfx: 'chair', vol: 0.5},
  // 2 sokak
  ...steps('street', 0.05, 4.4),
  ...steps('street', 5.9, 6.55),
  {scene: 'street', at: 0.75, sfx: 'squeak', vol: 0.45},
  {scene: 'street', at: 1.15, sfx: 'notice', vol: 0.55},
  {scene: 'street', at: 1.9, sfx: 'bus', vol: 0.75},
  {scene: 'street', at: 2.75, sfx: 'notice', vol: 0.5},
  {scene: 'street', at: 2.2, sfx: 'horn', vol: 0.4},
  {scene: 'street', at: 4.3, sfx: 'toss', vol: 0.6},
  {scene: 'street', at: 4.85, sfx: 'notice', vol: 0.55},
  {scene: 'street', at: 5.15, sfx: 'toss', vol: 0.6},
  {scene: 'street', at: 6.55, sfx: 'jump', vol: 0.45},
  {scene: 'street', at: 6.95, sfx: 'splash', vol: 0.7},
  ...steps('street', 7.15, 8.0),
  // 3 park
  {scene: 'park', at: 0.5, sfx: 'pluck', vol: 0.5},
  {scene: 'park', at: 0.85, sfx: 'pluck', vol: 0.5},
  {scene: 'park', at: 1.05, sfx: 'notice', vol: 0.55},
  {scene: 'park', at: 1.15, sfx: 'chew', vol: 0.45},
  {scene: 'park', at: 2.05, sfx: 'bounce', vol: 0.6},
  {scene: 'park', at: 2.35, sfx: 'bounce', vol: 0.35},
  {scene: 'park', at: 3.0, sfx: 'flutter', vol: 0.45},
  {scene: 'park', at: 4.0, sfx: 'grass', vol: 0.5},
  {scene: 'park', at: 4.5, sfx: 'morph', vol: 0.5},
  {scene: 'park', at: 5.0, sfx: 'notice', vol: 0.55},
  // 4 gece
  {scene: 'night', at: 0.2, sfx: 'zip', vol: 0.7},
  {scene: 'night', at: 0.7, sfx: 'spill', vol: 0.8},
  {scene: 'night', at: 0.8, sfx: 'float', vol: 0.45},
  {scene: 'night', at: 2.1, sfx: 'bonk', vol: 0.7},
  {scene: 'night', at: 2.95, sfx: 'bonk2', vol: 0.7},
  {scene: 'night', at: 3.8, sfx: 'bonk', vol: 0.65},
  {scene: 'night', at: 4.6, sfx: 'sigh', vol: 0.5},
  {scene: 'night', at: 5.6, sfx: 'glow0', vol: 0.5},
  {scene: 'night', at: 5.9, sfx: 'glow1', vol: 0.5},
  {scene: 'night', at: 6.2, sfx: 'glow2', vol: 0.5},
  {scene: 'night', at: 6.5, sfx: 'glow3', vol: 0.5},
  {scene: 'night', at: 5.6, sfx: 'riser', vol: 0.65},
  {scene: 'night', at: 7.95, sfx: 'bigclick', vol: 1.0},
  {scene: 'night', at: 8.05, sfx: 'harp', vol: 0.6},
  {scene: 'night', at: 9.0, sfx: 'shimmer', vol: 0.5},
  {scene: 'night', at: 10.2, sfx: 'sniff', vol: 0.5},
  {scene: 'night', at: 12.0, sfx: 'jump', vol: 0.5},
  ...steps('night', 12.3, 13.4, 0.2, 0.45),
  // 5 mutfak
  {scene: 'kitchen', at: 0.1, sfx: 'stool', vol: 0.55},
  {scene: 'kitchen', at: 0.6, sfx: 'jump', vol: 0.4},
  {scene: 'kitchen', at: 1.0, sfx: 'pencil', vol: 0.55},
  {scene: 'kitchen', at: 2.0, sfx: 'pencil_s', vol: 0.55},
  {scene: 'kitchen', at: 2.3, sfx: 'roll', vol: 0.6},
  {scene: 'kitchen', at: 4.0, sfx: 'tickmark', vol: 0.5},
  {scene: 'kitchen', at: 4.1, sfx: 'pencil_s', vol: 0.55},
  {scene: 'kitchen', at: 4.4, sfx: 'sprinkle', vol: 0.6},
  {scene: 'kitchen', at: 5.9, sfx: 'tickmark', vol: 0.5},
  {scene: 'kitchen', at: 6.0, sfx: 'pencil_s', vol: 0.55},
  {scene: 'kitchen', at: 6.4, sfx: 'plinks', vol: 0.6},
  {scene: 'kitchen', at: 8.2, sfx: 'tickmark', vol: 0.5},
  {scene: 'kitchen', at: 8.3, sfx: 'pencil_s', vol: 0.55},
  {scene: 'kitchen', at: 8.6, sfx: 'drizzle', vol: 0.6},
  {scene: 'kitchen', at: 9.9, sfx: 'tickmark', vol: 0.5},
  {scene: 'kitchen', at: 10.0, sfx: 'pencil_s', vol: 0.55},
  {scene: 'kitchen', at: 10.3, sfx: 'oven_open', vol: 0.6},
  {scene: 'kitchen', at: 10.9, sfx: 'oven_close', vol: 0.6},
  {scene: 'kitchen', at: 11.0, sfx: 'timer', vol: 0.5},
  {scene: 'kitchen', at: 12.0, sfx: 'ding', vol: 0.7},
  {scene: 'kitchen', at: 12.05, sfx: 'tickmark', vol: 0.5},
  {scene: 'kitchen', at: 12.4, sfx: 'oven_open', vol: 0.5},
  {scene: 'kitchen', at: 12.7, sfx: 'sizzle', vol: 0.6},
  // 6 tadım
  {scene: 'taste', at: 0.4, sfx: 'bite', vol: 0.95},
  {scene: 'taste', at: 0.7, sfx: 'chew', vol: 0.55},
  {scene: 'taste', at: 1.0, sfx: 'tapestop', vol: 0.7},
  {scene: 'taste', at: 2.0, sfx: 'fanfare', vol: 0.8},
  {scene: 'taste', at: 2.05, sfx: 'confetti', vol: 0.6},
  {scene: 'taste', at: 3.5, sfx: 'switch', vol: 0.7},
  {scene: 'taste', at: 3.9, sfx: 'hmm', vol: 0.6},
  {scene: 'taste', at: 5.5, sfx: 'bite', vol: 0.7},
  {scene: 'taste', at: 5.7, sfx: 'chew', vol: 0.45},
  {scene: 'taste', at: 6.4, sfx: 'ding', vol: 0.6},
  {scene: 'taste', at: 6.45, sfx: 'sparkle', vol: 0.55},
  // 7 kapanış
  {scene: 'end', at: 0.1, sfx: 'swell', vol: 0.5},
  {scene: 'end', at: 0.4, sfx: 'notice', vol: 0.4},
  {scene: 'end', at: 1.2, sfx: 'snap', vol: 0.6},
  {scene: 'end', at: 2.0, sfx: 'sparkle', vol: 0.4},
];

// Müziği kesen an (ısırıktan sonra donma): bu aralıkta müzik susar
export const SILENCE: [number, number][] = [
  [SCENES.night.start + 7.7, SCENES.night.start + 7.95], // "tık"tan hemen önce
  [SCENES.taste.start + 1.0, SCENES.taste.start + 2.0], // donma
];

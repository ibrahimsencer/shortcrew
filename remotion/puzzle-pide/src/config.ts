// ─────────────────────────────────────────────────────────────────────────────
//  TEK DÜZENLEME NOKTASI — renkler, metinler, zamanlamalar, ses efektleri, müzik.
//  Zamanlar saniye cinsinden. Sahne içi zamanlar (beats, caption.at, sfx.at) o
//  sahnenin başından itibaren sayılır; sahneyi kaydırınca sesler de birlikte kayar.
// ─────────────────────────────────────────────────────────────────────────────

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const DURATION_S = 60;
export const XFADE_S = 0.35; // sahne geçişlerinde çapraz geçiş süresi

export const PALETTE = {
  paper: '#FBF6EC', // krem arka plan
  paperDeep: '#F3EADB',
  ink: '#1A1A1A', // çubuk adam ve çizgiler
  floor: '#E8DCC6',
  wood: '#C98B4F',
  woodDark: '#9B6A3C',
  white: '#FFFFFF',
  gold: '#FFC83D',
  tomato: '#E8352A',
  pepper: '#2C9A47',
  dough: '#FFF0D4',
};

// Puzzle parçaları: sıra = 2x2 puzzle'daki yer (row, col)
export type IconKind = 'dough' | 'thermo' | 'tomato' | 'hourglass';
export type PieceDef = {
  id: string;
  color: string;
  dark: string;
  light: string;
  icon: IconKind;
  row: 0 | 1;
  col: 0 | 1;
};

export const PIECES: PieceDef[] = [
  {id: 'orange', color: '#FF8A1F', dark: '#C25A00', light: '#FFC089', icon: 'dough', row: 0, col: 0},
  {id: 'blue', color: '#2F8CFF', dark: '#1859B8', light: '#A2CBFF', icon: 'thermo', row: 0, col: 1},
  {id: 'green', color: '#2DBE6C', dark: '#17824A', light: '#A6EBC2', icon: 'tomato', row: 1, col: 0},
  {id: 'purple', color: '#8E4DFF', dark: '#5B26C4', light: '#D0B4FF', icon: 'hourglass', row: 1, col: 1},
];

export type Caption = {
  prefix?: string; // renkli yazılan ilk kısım ("Annemden:")
  text: string;
  at: number; // sahne içi saniye
  until?: number; // sahne içi saniye (yoksa sahne sonuna kadar)
  piece?: number; // PIECES indeksi (yazının yanındaki renkli parça)
  lines?: string[]; // çok satırlı kapanış yazısı için
};

export type SceneKey =
  | 'morning'
  | 'mother'
  | 'school'
  | 'market'
  | 'crossing'
  | 'meditation'
  | 'practice'
  | 'closing';

export const SCENE_ORDER: SceneKey[] = [
  'morning',
  'mother',
  'school',
  'market',
  'crossing',
  'meditation',
  'practice',
  'closing',
];

export const SCENES = {
  morning: {
    start: 0,
    end: 5,
    caption: null as Caption | null,
    beats: {sunRise: [0, 2.8], sitUp: [1.3, 2.1], cloud: 2.2, stretch: [2.5, 3.9], blink: 2.3},
  },
  mother: {
    start: 5,
    end: 12,
    caption: {prefix: 'Annemden:', text: 'hamur yoğurmak', at: 3.4, piece: 0} as Caption,
    beats: {motherKnead: [0.3, 2.6], manKnead: [1.7, 7.0], aha: 3.0, piece: 3.2},
  },
  school: {
    start: 12,
    end: 19,
    caption: {prefix: 'Okulda:', text: 'sıcaklık mayayı kabartır', at: 3.4, piece: 1} as Caption,
    beats: {write: [0.3, 1.6], turn: 1.8, rise: [1.9, 3.6], aha: 3.0, piece: 3.2},
  },
  market: {
    start: 19,
    end: 25,
    caption: {prefix: 'Pazarda:', text: 'mevsimin sebzesi', at: 2.6, piece: 2} as Caption,
    beats: {walk: [0.2, 1.4], offer: [1.4, 2.0], take: 2.2, piece: 2.9},
  },
  crossing: {
    start: 25,
    end: 31,
    caption: {prefix: 'Yolda:', text: 'beklemeyi', at: 2.4, piece: 3} as Caption,
    beats: {tap: [0.3, 1.6], calm: 1.7, piece: 2.2, green: 3.3, walk: [3.5, 5.0], tired: 5.0},
  },
  meditation: {
    start: 31,
    end: 46,
    caption: {text: 'Parçalar hep oradaydı.\nEksik olan duraktı.', at: 12.7} as Caption, // \n = satır sonu
    beats: {
      dim: [0, 1.6],
      leave: [1.0, 3.0], // parçalar buluttan çıkar, yörüngeye girer
      try1: [3.0, 6.0], // iki parça: "neredeyse" → geri seker
      try2: [6.0, 9.8], // üç parça oturur, dördüncü uymaz → dağılır
      try3: [9.8, 12.4], // turuncu+mavi+yeşil oturur, mor yavaşça döner → "tık"
      burst: 12.4,
    },
  },
  practice: {
    start: 46,
    end: 56,
    caption: null as Caption | null,
    beats: {
      walkIn: [0, 1.1],
      knead: [1.1, 2.7],
      chop: [2.7, 4.1],
      rest: [4.1, 6.4], // hamur sıcak köşede bekler, kabarır
      oven: [6.4, 8.0],
      mom: [8.0, 10.0],
    },
  },
  closing: {
    start: 56,
    end: 60,
    caption: {
      text: '',
      lines: ['Öğrenmek parçaları toplar.', 'Durmak onları birleştirir.'],
      at: 0.5,
    } as Caption,
    beats: {fadeOut: [59, 60]}, // mutlak saniye
  },
};

// ── Müzik ───────────────────────────────────────────────────────────────────
// public/music/ambient.m4a yoksa video sessiz (yalnız efektler) render edilir.
// Değiştirmek için: bash scripts/make_music.sh <telifsiz-parça.m4a|mp3|wav>
export const MUSIC = {
  src: 'music/ambient.m4a',
  volume: 0.55,
  meditationBoost: 1.15, // meditasyonda hafifçe yükselir
};

// ── Ses efektleri (scripts/make_sfx.py ile kodla üretilir) ───────────────────
export type Cue = {scene: SceneKey; at: number; sfx: string; vol?: number};

export const SFX: Cue[] = [
  // 1 sabah
  {scene: 'morning', at: 0.3, sfx: 'birds', vol: 0.55},
  {scene: 'morning', at: 1.3, sfx: 'whoosh', vol: 0.35},
  {scene: 'morning', at: 2.2, sfx: 'pop', vol: 0.35},
  {scene: 'morning', at: 2.6, sfx: 'whoosh', vol: 0.4},
  // 2 anne
  {scene: 'mother', at: 0.5, sfx: 'knead', vol: 0.6},
  {scene: 'mother', at: 1.3, sfx: 'knead', vol: 0.6},
  {scene: 'mother', at: 2.1, sfx: 'knead', vol: 0.6},
  {scene: 'mother', at: 2.6, sfx: 'knead', vol: 0.5},
  {scene: 'mother', at: 3.2, sfx: 'pop', vol: 0.8},
  {scene: 'mother', at: 3.35, sfx: 'whoosh', vol: 0.55},
  {scene: 'mother', at: 4.15, sfx: 'click_soft', vol: 0.9},
  // 3 okul
  {scene: 'school', at: 0.3, sfx: 'chalk', vol: 0.7},
  {scene: 'school', at: 1.9, sfx: 'bubble', vol: 0.7},
  {scene: 'school', at: 2.7, sfx: 'bubble', vol: 0.5},
  {scene: 'school', at: 3.2, sfx: 'pop', vol: 0.8},
  {scene: 'school', at: 3.35, sfx: 'whoosh', vol: 0.55},
  {scene: 'school', at: 4.15, sfx: 'click_soft', vol: 0.9},
  // 4 pazar
  {scene: 'market', at: 0.0, sfx: 'market', vol: 0.55},
  {scene: 'market', at: 2.2, sfx: 'click_soft', vol: 0.5},
  {scene: 'market', at: 2.9, sfx: 'pop', vol: 0.8},
  {scene: 'market', at: 3.05, sfx: 'whoosh', vol: 0.55},
  {scene: 'market', at: 3.85, sfx: 'click_soft', vol: 0.9},
  // 5 yaya geçidi
  {scene: 'crossing', at: 0.0, sfx: 'beep', vol: 0.35},
  {scene: 'crossing', at: 0.2, sfx: 'car', vol: 0.8},
  {scene: 'crossing', at: 0.4, sfx: 'tap', vol: 0.6},
  {scene: 'crossing', at: 0.75, sfx: 'tap', vol: 0.6},
  {scene: 'crossing', at: 0.8, sfx: 'beep', vol: 0.35},
  {scene: 'crossing', at: 1.1, sfx: 'tap', vol: 0.6},
  {scene: 'crossing', at: 1.45, sfx: 'tap', vol: 0.6},
  {scene: 'crossing', at: 1.6, sfx: 'beep', vol: 0.35},
  {scene: 'crossing', at: 1.8, sfx: 'breath_in', vol: 0.5},
  {scene: 'crossing', at: 2.0, sfx: 'car', vol: 0.7},
  {scene: 'crossing', at: 2.2, sfx: 'pop', vol: 0.8},
  {scene: 'crossing', at: 2.35, sfx: 'whoosh', vol: 0.55},
  {scene: 'crossing', at: 2.4, sfx: 'beep', vol: 0.35},
  {scene: 'crossing', at: 3.15, sfx: 'click_soft', vol: 0.9},
  {scene: 'crossing', at: 3.3, sfx: 'green', vol: 0.7},
  {scene: 'crossing', at: 5.05, sfx: 'clunk', vol: 0.25},
  // 6 meditasyon
  {scene: 'meditation', at: 0.3, sfx: 'swell', vol: 0.45},
  {scene: 'meditation', at: 0.9, sfx: 'breath_in', vol: 0.55},
  {scene: 'meditation', at: 1.1, sfx: 'scatter', vol: 0.35},
  {scene: 'meditation', at: 2.8, sfx: 'breath_out', vol: 0.5},
  {scene: 'meditation', at: 4.7, sfx: 'breath_in', vol: 0.5},
  {scene: 'meditation', at: 4.9, sfx: 'boing', vol: 0.7},
  {scene: 'meditation', at: 6.6, sfx: 'breath_out', vol: 0.45},
  {scene: 'meditation', at: 7.15, sfx: 'snap', vol: 0.7},
  {scene: 'meditation', at: 7.55, sfx: 'snap', vol: 0.7},
  {scene: 'meditation', at: 8.45, sfx: 'clunk', vol: 0.8},
  {scene: 'meditation', at: 8.95, sfx: 'scatter', vol: 0.6},
  {scene: 'meditation', at: 9.3, sfx: 'breath_in', vol: 0.5},
  {scene: 'meditation', at: 10.75, sfx: 'snap', vol: 0.75},
  {scene: 'meditation', at: 11.05, sfx: 'snap', vol: 0.75},
  {scene: 'meditation', at: 11.35, sfx: 'snap', vol: 0.75},
  {scene: 'meditation', at: 12.4, sfx: 'snap_final', vol: 1.0},
  {scene: 'meditation', at: 12.45, sfx: 'chime', vol: 0.85},
  // 7 uygulama
  {scene: 'practice', at: 1.25, sfx: 'knead', vol: 0.6},
  {scene: 'practice', at: 1.65, sfx: 'knead', vol: 0.6},
  {scene: 'practice', at: 2.05, sfx: 'knead', vol: 0.6},
  {scene: 'practice', at: 2.45, sfx: 'knead', vol: 0.6},
  {scene: 'practice', at: 2.95, sfx: 'chop', vol: 0.6},
  {scene: 'practice', at: 3.25, sfx: 'chop', vol: 0.6},
  {scene: 'practice', at: 3.55, sfx: 'chop', vol: 0.6},
  {scene: 'practice', at: 3.85, sfx: 'chop', vol: 0.6},
  {scene: 'practice', at: 4.75, sfx: 'click_soft', vol: 0.5},
  {scene: 'practice', at: 4.9, sfx: 'tick', vol: 0.6},
  {scene: 'practice', at: 5.3, sfx: 'bubble', vol: 0.6},
  {scene: 'practice', at: 5.5, sfx: 'tick', vol: 0.6},
  {scene: 'practice', at: 6.1, sfx: 'tick', vol: 0.6},
  {scene: 'practice', at: 6.9, sfx: 'oven', vol: 0.7},
  {scene: 'practice', at: 7.2, sfx: 'steam', vol: 0.6},
  {scene: 'practice', at: 8.9, sfx: 'ding', vol: 0.7},
  {scene: 'practice', at: 9.35, sfx: 'crunch', vol: 0.6},
  // 8 kapanış
  {scene: 'closing', at: 0.1, sfx: 'swell', vol: 0.5},
  {scene: 'closing', at: 0.35, sfx: 'chime', vol: 0.35},
];

# Turkish voice, Chatterbox Multilingual (MIT) on the CPU, weights in ./ck.
# python say.py part/parts < lines ; a line is: id|seeds|exaggeration|cfg|temperature|reference.wav or empty|text
import sys, time, torch, torchaudio
from pathlib import Path
from chatterbox.mtl_tts import ChatterboxMultilingualTTS as C
p, n = map(int, sys.argv[1].split('/')); torch.set_num_threads(2); m = C.from_local('ck', 'cpu'); own = m.conds; Path('takes').mkdir(exist_ok=True)
jobs = [(i, int(s), *map(float, r[:3]), r[3], r[4]) for i, seeds, *r in (l.rstrip('\n').split('|', 6) for l in sys.stdin if l.strip()) for s in seeds.split(',')]
for i, s, e, c, t, ref, text in jobs[p::n]:
    out = Path(f'takes/{i}_{s}.wav')
    if out.exists(): continue
    if not ref: m.conds = own
    torch.manual_seed(s); a = time.time(); w = m.generate(text, language_id='tr', exaggeration=e, cfg_weight=c, temperature=t, audio_prompt_path=ref or None)
    torchaudio.save(str(out), w, m.sr); print(out.stem, round(w.shape[1] / m.sr, 1), 's in', round(time.time() - a), flush=True)

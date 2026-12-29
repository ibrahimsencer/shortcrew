# Turkish voice, Chatterbox Multilingual (MIT) on the CPU, weights in ./ck. stdin: name|exaggeration|cfg|temperature|reference.wav or empty|text
import sys, time, torch, torchaudio
from chatterbox.mtl_tts import ChatterboxMultilingualTTS as C
torch.set_num_threads(4)
t=time.time(); m=C.from_local('ck','cpu'); print('load',round(time.time()-t),flush=True)
for l in sys.stdin:
    n,e,c,tp,ref,x=l.strip().split('|',5); t=time.time(); torch.manual_seed(5)
    w=m.generate(x,language_id='tr',exaggeration=float(e),cfg_weight=float(c),temperature=float(tp),audio_prompt_path=ref or None)
    torchaudio.save(f'{n}.wav',w,m.sr); print(n,round(w.shape[1]/m.sr,1),'s in',round(time.time()-t),flush=True)

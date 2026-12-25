"""Tomas con Chatterbox Turbo en CPU. Uso: grabar.py voz_ref n_tomas [frases]"""
import json, sys, time
from pathlib import Path
import numpy as np, soundfile as sf, torch
from chatterbox.tts_turbo import ChatterboxTurboTTS
A = Path(__file__).parent
torch.set_num_threads(8)
G = json.load(open(A/'guion.json', encoding='utf-8'))
ref, N = sys.argv[1], int(sys.argv[2])
F = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else range(1, len(G)+1)
def recortar(a, sr):
    v = int(sr*.01); e = np.sqrt(np.convolve(a**2, np.ones(v)/v, 'same'))
    z = np.where(e > e.max()*.03)[0]
    a = a[max(0, z[0]-int(.02*sr)):z[-1]+int(.06*sr)].copy(); f = int(.008*sr)
    a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f); return a
m = ChatterboxTurboTTS.from_local(A.parent/'chatterbox'/'modelo', 'cuda'); sr = m.sr
m.prepare_conditionals(str(A/f'ref_{ref}.wav'))
(A/'tomas'/ref).mkdir(exist_ok=True)
for i in F:
    for n in range(1, N+1):
        s = A/'tomas'/ref/f'f{i:02}_t{n}.wav'
        if s.exists(): continue
        t0 = time.time(); torch.manual_seed(1000*i+n)
        with torch.inference_mode(): a = recortar(m.generate(G[i-1]['voz'], temperature=.8).squeeze().numpy(), sr)
        a = a*(.09/np.sqrt((a**2).mean())); a = a*min(1, .89/abs(a).max()); sf.write(s, a, sr)
        print(ref, i, n, f'{len(a)/sr:.2f}s en {time.time()-t0:.0f}s', flush=True)

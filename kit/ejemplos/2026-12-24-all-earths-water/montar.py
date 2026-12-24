"""Monta voz_A/B/C.wav y .json (reloj del video) con las tomas elegidas."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf

AQUI = Path(__file__).parent
G = [
    ("All of Earth's water fits in THIS ball.", .18),
    ("Every ocean. All the ice. Even the water in YOU!", .18),
    ("Peel it off, and our planet goes bone dry.", .18),
    ("Just eight hundred sixty miles wide.", .14),
    ("The Moon could hold fifteen of them!", .2),
    ("But ninety-seven percent of it is ocean.", .18),
    ("So keep only the fresh lakes and rivers.", .25),
    ("And you get... THIS.", .35),
    ("Thirty-five miles wide.", .2),
    ("Most of the water we need every day comes from that tiny drop.", .22),
    ("Big ball. But we live off the drop.", .25),
]
TOMAS = {
    'A': [4, 3, 2, 7, 3, 4, 2, 1, 3, 3, 8],
    'B': [3, 4, 1, 11, 2, 1, 3, 4, 4, 4, 6],
    'C': [1, 2, 3, 10, 4, 2, 1, 3, 2, 2, 3],
}
for v, tomas in TOMAS.items():
    o, T, t = [], [], 0
    for i, ((frase, pausa), n) in enumerate(zip(G, tomas), 1):
        a, sr = sf.read(AQUI / 'tomas' / f'f{i:02}_t{n}.wav')
        T.append(dict(frase=frase, toma=n, inicio=round(t / sr, 3), fin=round((t + len(a)) / sr, 3)))
        p = np.zeros(int(pausa * sr))
        o += [a, p]
        t += len(a) + len(p)
    y = np.concatenate(o)
    sf.write(AQUI / f'voz_{v}.wav', y, sr)
    (AQUI / f'voz_{v}.json').write_text(json.dumps(T, indent=1), encoding='utf-8')
    print(f'{v}: {t / sr:.2f}s  pico {20 * np.log10(abs(y).max()):.1f} dB  ' + ' '.join(f"{x['inicio']:.1f}" for x in T))

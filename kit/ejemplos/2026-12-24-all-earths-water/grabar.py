"""Graba el guion del agua con Chatterbox Turbo: 4 tomas por frase y 3 versiones montadas."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from chatterbox.tts_turbo import ChatterboxTurboTTS

AQUI = Path(__file__).parent
TOMAS = AQUI / 'tomas'
TOMAS.mkdir(exist_ok=True)
# frase, duracion de referencia (s), pausa posterior (s)
G = [
    ("All of Earth's water fits in this ball.", 1.8, .25),
    ("Every ocean. All the ice. Even the water in you!", 2.8, .25),
    ("Peel it off, and our planet goes bone dry.", 2.4, .25),
    ("Just eight hundred sixty miles wide.", 2.2, .2),
    ("The Moon could hold fifteen of them!", 1.6, .3),
    ("But ninety-seven percent of it is ocean.", 2.3, .25),
    ("So keep only the fresh lakes and rivers.", 2.1, .35),
    ("And you get... this.", 1.1, .45),
    ("Thirty-five miles wide.", 1.4, .3),
    ("Most of the water we need every day comes from that tiny drop.", 3.7, .3),
    ("Big ball. But we live off the drop.", 2.0, .3),
]


def recortar(a, sr):
    """Quita el silencio de los extremos y suaviza los bordes."""
    v = int(sr * .01)
    e = np.sqrt(np.convolve(a ** 2, np.ones(v) / v, 'same'))
    z = np.where(e > e.max() * .03)[0]
    a = a[max(0, z[0] - int(.02 * sr)):z[-1] + int(.06 * sr)].copy()
    f = int(.008 * sr)
    a[:f] *= np.linspace(0, 1, f)
    a[-f:] *= np.linspace(1, 0, f)
    return a


m = ChatterboxTurboTTS.from_local(AQUI.parent / 'chatterbox' / 'modelo', 'cuda')
sr = m.sr
versiones = [[], [], []]
for i, (t, ref, _) in enumerate(G, 1):
    c = []
    for n in range(4):
        torch.manual_seed(1000 * i + n)
        with torch.inference_mode():
            a = recortar(m.generate(t, temperature=.75).squeeze().numpy(), sr)
        a = a * (.09 / np.sqrt((a ** 2).mean()))
        a = a * min(1, .89 / abs(a).max())
        sf.write(TOMAS / f'f{i:02}_t{n + 1}.wav', a, sr)
        c.append((len(a) / sr, n + 1, a))
    med = np.median([x[0] for x in c])
    orden = sorted(c, key=lambda x: abs(x[0] - med))
    aviso = '' if .6 * ref < med < 1.6 * ref else '  <-- REVISAR'
    print(f"{i:2} ref {ref:.1f}  " + ' '.join(f't{x[1]}={x[0]:.2f}' for x in c) + f'  fuera t{orden[3][1]}{aviso}', flush=True)
    for v, x in zip(versiones, orden[:3]):
        v.append(x)

for nombre, v in zip('ABC', versiones):
    o, T, t = [], [], 0.
    for (texto, _, pausa), (d, n, a) in zip(G, v):
        T.append(dict(frase=texto, toma=n, inicio=round(t, 3), fin=round(t + d, 3)))
        o += [a, np.zeros(int(pausa * sr))]
        t += d + int(pausa * sr) / sr
    sf.write(AQUI / f'voz_{nombre}.wav', np.concatenate(o), sr)
    (AQUI / f'voz_{nombre}.json').write_text(json.dumps(T, indent=1), encoding='utf-8')
    print(f'version {nombre}: {t:.2f}s, tomas {[x[1] for x in v]}')

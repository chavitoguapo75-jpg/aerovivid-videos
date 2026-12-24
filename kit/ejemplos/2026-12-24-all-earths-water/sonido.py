"""Mezcla: voz A + musica original sintetizada + efectos, cada uno en el segundo de su accion."""
from pathlib import Path

import numpy as np
import soundfile as sf

A = Path(__file__).parent
SR, DUR = 44100, 27.4
N = int(SR * DUR)
g = np.random.default_rng(1)


def tiempo(d):
    return np.arange(int(SR * d)) / SR


def filtro(x, lo=0, hi=20000):
    """pasa banda suave por FFT"""
    X, f = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    h = 1 / (1 + (f / hi) ** 6)
    if lo:
        h *= 1 - 1 / (1 + (f / lo) ** 6)
    return np.fft.irfft(X * h, len(x))


def ruido(d, lo, hi):
    x = filtro(g.standard_normal(int(SR * d)), lo, hi)
    return x / abs(x).max()


def campana(x, sube, d):
    """entrada en 'sube' s y caida exponencial"""
    t = np.arange(len(x)) / SR
    return x * np.minimum(1, t / sube) * np.exp(-np.maximum(0, t - sube) / d)


fx, mus = np.zeros((N, 2)), np.zeros((N, 2))


def pon(x, t, vol=1., pan=0., donde=None):
    donde = fx if donde is None else donde
    i = max(0, int(t * SR))
    x = x[:max(0, N - i)]
    donde[i:i + len(x), 0] += x * vol * np.sqrt((1 - pan) / 2) * 1.41
    donde[i:i + len(x), 1] += x * vol * np.sqrt((1 + pan) / 2) * 1.41


def golpe(d=1.6, f0=95, f1=34):
    t = tiempo(d)
    f = f1 + (f0 - f1) * np.exp(-t * 14)
    return campana(np.sin(2 * np.pi * np.cumsum(f) / SR) + .25 * ruido(d, 20, 240), .004, d / 3.5)


def soplo(d, lo, hi, pico=.6):
    """barrido de aire que llega al maximo en 'pico' (fraccion)"""
    t = np.linspace(0, 1, int(SR * d))
    return ruido(d, lo, hi) * np.where(t < pico, (t / pico) ** 2.2, np.exp(-(t - pico) * 9))


def plop(f=420, d=.28):
    t = tiempo(d)
    fr = f * (1 + 1.5 * (t / d) ** .7)
    return campana(np.sin(2 * np.pi * np.cumsum(fr) / SR), .004, .055)


def cristal(f, d=2.2):
    t = tiempo(d)
    return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * k) for m, a, k in ((1, 1, 2.2), (2.76, .4, 4), (5.4, .18, 7))) * np.minimum(1, t / .003)


# --- efectos (segundos de la voz A)
pon(soplo(1.5, 60, 900, .95), .05, .30)
pon(golpe(), 1.49, .85)
pon(soplo(1.3, 200, 3200, .7), 2.25, .42, -.35)
for i in range(16):
    pon(plop(g.uniform(300, 900), .2), 2.45 + i * .055, .10, g.uniform(-.7, .7))
for q in (3.18, 3.34, 3.52, 3.70, 3.86, 4.02):
    pon(campana(ruido(.22, 1800, 9000), .001, .03) + .5 * golpe(.22, 260, 120), q, .24, g.uniform(-.6, .6))
pon(soplo(1.1, 400, 5000, .85), 4.3, .22, .3)
for i in range(26):
    pon(plop(g.uniform(700, 1700), .14), 4.4 + 1.0 * g.random(), .06, g.uniform(-.8, .8))
pon(soplo(2.1, 120, 1500, .45), 5.7, .34)
v = ruido(2.9, 180, 850) * (.6 + .4 * np.sin(tiempo(2.9) * 2.3)) * np.hanning(int(SR * 2.9))
pon(v, 5.65, .26, .2)
pon(soplo(1.5, 150, 2200, .85), 8.25, .30)
pon(plop(120, .7), 9.55, .8)
pon(golpe(.9, 80, 45), 9.55, .4)
for i, q in enumerate((10.62, 10.92, 11.22, 11.52)):
    pon(plop(170 * 1.26 ** i, .35), q + .33, .55, -.2)
    pon(golpe(.35, 110 + 25 * i, 60 + 12 * i), q + .33, .30)
pon(cristal(1174.7, 1.2), 12.0, .10)
pon(soplo(1.1, 300, 4000, .8), 13.15, .22)
mar = ruido(2.4, 40, 700) * np.hanning(int(SR * 2.4))
pon(mar, 13.4, .34)
pon(golpe(1.4, 70, 32), 14.70, .7)
pon(campana(ruido(.9, 500, 8000), .003, .16), 15.42, .5)
for i in range(30):
    pon(plop(g.uniform(500, 1500), .15), 15.45 + 1.0 * g.random() ** 1.5, .08, g.uniform(-.9, .9))
t = tiempo(2.6)
pon(np.sin(2 * np.pi * np.cumsum(700 * np.exp(-t * .9)) / SR) * np.hanning(len(t)) * .5, 16.2, .10)
pon(soplo(2.0, 80, 1300, .93), 17.4, .42)
pon(plop(900, .35), 19.38, .75)
pon(cristal(1760, 2.0), 19.40, .14)
pon(cristal(1318.5, 2.4), 20.80, .16)
pon(cristal(1975.5, 2.0), 20.95, .07, .4)
r = ruido(3.0, 600, 4200) * (.55 + .45 * filtro(np.abs(g.standard_normal(int(SR * 3))), 0, 7) / .8) * np.hanning(int(SR * 3))
pon(r, 21.8, .16, -.2)
for i in range(18):
    pon(plop(g.uniform(500, 1200), .13), 22 + 2.4 * g.random(), .05, g.uniform(-.7, .7))
pon(plop(800, .3), 24.40, .30)
pon(golpe(.8, 85, 42), 25.25, .5)
pon(golpe(1.2, 95, 32), 26.70, .9)
pon(soplo(.75, 80, 1800, .97), 26.72, .40)

# --- musica original: re menor, pulso a 100 ppm; se apaga antes de la gota
COMPAS = 2.4
AC = [(50, 57, 62, 65, 69), (46, 53, 58, 62, 65), (41, 53, 57, 60, 65), (48, 55, 60, 64, 67)]


def nota(m):
    return 440 * 2 ** ((m - 69) / 12)


for c in range(int(DUR / COMPAS) + 1):
    t0 = c * COMPAS
    if t0 >= DUR:
        break
    t = tiempo(COMPAS + .8)
    env = np.minimum(1, t / .5) * np.minimum(1, np.maximum(0, COMPAS + .8 - t) / .8)
    for j, m in enumerate(AC[c % 4]):
        f = nota(m)
        x = sum(np.sin(2 * np.pi * f * k * (1 + dt) * t + j) / k ** 1.6 for k in (1, 2, 3, 4) for dt in (-.0016, .0016))
        pon(x * env, t0, .020, (-.5 + .25 * j), mus)
    for q in range(8):
        a = t0 + q * COMPAS / 8
        m = AC[c % 4][(0, 2, 3, 4, 3, 2, 4, 3)[q]] + 12
        tt = tiempo(.5)
        pon(np.exp(-tt * 9) * (np.sin(2 * np.pi * nota(m) * tt) + .3 * np.sin(4 * np.pi * nota(m) * tt)), a, .055, .35 * (-1) ** q, mus)
        if q % 2 == 0:
            pon(golpe(.3, 100, 44), a, .16, 0, mus)
T = np.arange(N) / SR
arco = np.interp(T, [0, .3, 14, 17.3, 18.2, 19.4, 20.4, 22, 25, 26.7, 27.4], [.8, .8, 1.15, 1.2, .12, 0, .45, .7, 1.0, 1.1, .8])
mus *= 1.5 * arco[:, None]

# --- voz y mezcla
v, sr = sf.read(A / 'voz_A.wav')
v = np.interp(np.arange(int(len(v) / sr * SR)) / SR, np.arange(len(v)) / sr, v)
v = np.pad(v, (0, max(0, N - len(v))))[:N]
e = np.sqrt(np.maximum(0, filtro(v ** 2, 0, 5)))
habla = np.clip(e / .03, 0, 1)
baja = 1 - .62 * habla
mix = v[:, None] * 1.0 + mus * baja[:, None] * .9 + fx * (1 - .35 * habla)[:, None] * .42
mix *= np.minimum(1, (N - np.arange(N)) / (.02 * SR))[:, None]
mix = np.tanh(mix * 1.1) / 1.1
sf.write(A / 'mezcla.wav', mix * .9 / abs(mix).max(), SR)
rms = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
m = habla > .8
print(f'voz {rms(v[m]):.1f} dB, musica bajo la voz {rms((mus * baja[:, None] * .9)[m]):.1f} dB, efectos {rms((fx * .27)[m]):.1f} dB, pico {abs(mix).max():.2f}')

"""Mezcla: voz + musica original sintetizada + efectos, cada uno en el segundo de su accion."""
from pathlib import Path

import numpy as np
import soundfile as sf

A = Path(__file__).parent
import json
PL = json.load(open(A / 'planos.json'))
PAL = json.load(open(A / 'palabras.json'))
SR, DUR = 44100, round(PL['dur'] * 30) / 30
IN = {n: a for n, a, b in PL['planos']}
FI = {n: b for n, a, b in PL['planos']}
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



def w(fr, p, fin=False):
    x = [q for q in PAL if q['frase'] == fr and q['palabra'].lower() == p.lower()][0]
    return x['fin' if fin else 'inicio']


def trueno(d=2.2, cerca=1.):
    """chasquido + desgarro + retumbo"""
    t = tiempo(d)
    x = cerca * campana(ruido(d, 900, 14000), .0008, .045)
    for q in (.03, .07, .12, .2, .31):
        x += cerca * .6 * np.roll(campana(ruido(d, 500, 9000), .001, .03), int(q * SR)) * (t > q)
    r = ruido(d, 25, 260) * (.55 + .45 * filtro(np.abs(g.standard_normal(len(t))), 0, 6) / .8)
    x += 1.1 * campana(r, .02, d / 3.2) + .7 * np.pad(golpe(1.2, 80, 30), (0, max(0, len(t) - int(1.2 * SR))))[:len(t)]
    return x / abs(x).max()


def zumbido(d, f=120):
    """corriente electrica: chisporroteo sobre zumbido"""
    t = tiempo(d)
    x = sum(np.sign(np.sin(2 * np.pi * f * k * t)) / k ** 1.3 for k in (1, 2, 3)) * .22
    c = ruido(d, 1500, 11000) * (filtro((g.random(len(t)) < .0025) * 1., 0, 500) * 60).clip(0, 1)
    x = filtro(x, 80, 3500) + c
    return x / abs(x).max() * np.minimum(1, np.minimum(t / .03, (d - t) / .05))


# --- efectos, cada uno en el segundo de su accion
pon(trueno(1.6, .05), .30, .30, -.5)
H = w(1, 'hits')
pon(trueno(2.4), H, 1.25)
pon(zumbido(.75), H + .05, .30)
a = IN['2a']
pon(campana(ruido(.5, 700, 7000), .001, .07), a + .10, .5)
for i, m in enumerate((72, 76, 79, 84)):            # fanfarria del trofeo
    t = tiempo(.9 if i == 3 else .16)
    f = 440 * 2 ** ((m - 69) / 12)
    x = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.1 for k in range(1, 9)) * np.minimum(1, t / .012) * np.exp(-t * (3 if i == 3 else 5))
    pon(filtro(x, 200, 4500), a + .16 + i * .11, .13)
pon(soplo(1.3, 200, 2600, .8), IN['2b'] - .1, .28)
pon(trueno(2.0, .5), w(2, 'fifteen'), .8, .4)
d = FI['3b'] - IN['3a']
pon(zumbido(d, 100), IN['3a'], .26, .4)
pon(ruido(d, 60, 500) * .6, IN['3a'], .22, .3)
pon(campana(ruido(1.6, 2500, 12000), .25, .5), IN['3b'] + .15, .34)          # chisporroteo del malvavisco
pon(cristal(1568, .9), w(3, 'Sun') + .02, .12)
d = FI['4'] - IN['4']
pon(zumbido(d, 140), IN['4'], .30)
for i in range(14):
    pon(campana(ruido(.1, 1500, 12000), .0006, .014), IN['4'] + g.random() * d, .35, g.uniform(-.8, .8))
d = FI['5a'] - w(5, 'sweat')
x = ruido(d, 1800, 9000) * np.linspace(.1, 1, int(SR * d)) ** 1.4
pon(x, w(5, 'sweat'), .30)
t = tiempo(d)
pon(np.sin(2 * np.pi * np.cumsum(900 + 900 * (t / d) ** 2) / SR) * (t / d) ** 2 * .5, w(5, 'sweat'), .12)      # tetera
F = w(5, 'fly')
pon(plop(180, .35), F, 1.0)
pon(golpe(.8, 120, 45), F, .7)
pon(campana(ruido(.5, 900, 9000), .001, .09), F, .5)
t = tiempo(.8)
pon(np.sin(2 * np.pi * np.cumsum(500 + 1100 * t / .8 + 40 * np.sin(t * 60)) / SR) * np.hanning(len(t)), F + .05, .14, .3)
t = tiempo(.9)
x = ruido(.9, 3000, 9000) * (.5 + .5 * np.sin(2 * np.pi * 24 * t)) * np.hanning(len(t))
pon(x, IN['6'] + .15, .16, .3)
pon(cristal(1318.5, 1.4), w(6, 'tattoo') + .05, .15, .2)
N9 = w(7, 'nine')
for i in range(10):
    if i != 5:
        pon(plop(330 * 2 ** ((0, 2, 4, 5, 7, 0, 9, 11, 12, 14)[i] / 12), .22), N9 + .05 * i, .20, -.6 + .13 * i)
A8, B8 = w(8, 'hit') - .12, FI['8'] - .28
for i in range(7):
    q = A8 + (B8 - A8) * i / 6
    pon(trueno(.9, .8), q, .72 + .05 * i, (-1) ** i * .3)
    pon(cristal(523 * 2 ** ((0, 2, 4, 5, 7, 9, 11)[i] / 12), .5), q, .16)
gr = tiempo(.05)
for i in range(26):                                 # grillos en la caseta
    pon(np.sin(2 * np.pi * 4300 * gr) * np.hanning(len(gr)), IN['9'] + .15 + (i // 3) * .42 + (i % 3) * .06, .05 * (IN['9'] + .15 + (i // 3) * .42 < w(9, 'inside') - .15), .5)
pon(trueno(2.2), w(9, 'inside'), 1.25)
pon(zumbido(.6), w(9, 'inside') + .05, .32, .2)
pon(trueno(2.0, .12), w(10, 'hear') + .15, .55, -.5)
for i in range(16):                                 # pasos corriendo
    q = IN['10a'] + .12 + i * np.pi / 26
    if q < w(10, 'indoors') + .1:
        pon(campana(ruido(.12, 150, 2600), .002, .025) + .5 * golpe(.12, 150, 80), q, .32, .7 - i * .09)
pon(golpe(.5, 170, 70) + campana(ruido(.5, 200, 3000), .001, .04), w(10, 'indoors', True) + .05, .45)
pon(trueno(1.4, .1), w(10, 'find'), .45, -.5)
pon(soplo(.7, 100, 1500, .95), DUR - .62, .25)

# --- musica original: pizzicato travieso en do menor a 112 ppm, con silencios en los golpes
NEG = 60 / 112
BAJO = [36, 43, 39, 43, 32, 39, 34, 41]
MEL = [(0, 72), (.5, 75), (1, 74), (1.5, 71), (2, 72), (3, 67), (4, 68), (4.5, 72), (5, 75), (6, 74), (6.5, 70), (7, 71)]


def pizz(m, d=.45, k=1.):
    t = tiempo(d)
    f = 440 * 2 ** ((m - 69) / 12)
    return sum(np.sin(2 * np.pi * f * n * t) * np.exp(-t * (7 + 5 * n)) / n for n in range(1, 7)) * np.minimum(1, t / .003) * k


b = 0
while b * NEG < DUR:
    c = b % 8
    pon(pizz(BAJO[c] + 12, .6), b * NEG, .15, 0, mus)
    pon(campana(ruido(.06, 5000, 14000), .001, .012), (b + .5) * NEG, .035, .3, mus)
    if c % 2:
        for n in (60, 63, 67) if c < 4 else (60, 63, 68):
            pon(pizz(n, .2), b * NEG, .035, -.3, mus)
    for p, m in MEL:
        if int(p) == c:
            pon(pizz(m, .4), (b + p % 1) * NEG, .085, .25, mus)
    b += 1
T = np.arange(N) / SR
I9 = w(9, 'inside')
pts = [(0, .7), (H - .12, .8), (H, 0), (IN['2a'] + .5, 0), (IN['2a'] + .8, .9), (F - .05, 1), (F, .1), (F + .6, .3), (IN['6'], .9), (A8 - .2, 1), (A8, .55), (B8, .55),
       (IN['9'], .0), (IN['10a'], 0), (IN['10a'] + .1, 1.05), (IN['10b'] - .02, 1.05), (IN['10b'], .7), (DUR, .7)]
mus *= 1.7 * np.interp(T, [p[0] for p in pts], [p[1] for p in pts])[:, None]

# --- mezcla
v, sr = sf.read(A / 'voz.wav')
v = np.interp(np.arange(int(len(v) / sr * SR)) / SR, np.arange(len(v)) / sr, v)
v = np.pad(v, (0, max(0, N - len(v))))[:N]
habla = np.clip(np.sqrt(np.maximum(0, filtro(v ** 2, 0, 5))) / .03, 0, 1)
baja = 1 - .55 * habla
mix = v[:, None] * 1.05 + mus * baja[:, None] * .9 + fx * (1 - .70 * habla)[:, None] * .42
mix *= np.minimum(1, (N - np.arange(N)) / (.02 * SR))[:, None]
mix = np.tanh(mix * 1.1) / 1.1
sf.write(A / 'mezcla.wav', mix * .9 / abs(mix).max(), SR)
rms = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
m = habla > .8
print(f'voz {rms(v[m]):.1f} dB, musica bajo la voz {rms((mus * baja[:, None] * .9)[m]):.1f} dB, efectos {rms((fx * .126)[m]):.1f} dB')
for k in range(1, 11):                              # voz frente al resto, frase a frase
    p = [q for q in PAL if q['frase'] == k]
    s = slice(int(p[0]['inicio'] * SR), int(p[-1]['fin'] * SR))
    r = mus * baja[:, None] * .9 + fx * (1 - .70 * habla)[:, None] * .42
    print(k, f'voz sobre el resto: {rms(v[s]) - rms(r[s]):.1f} dB')

"""Une fotogramas + textos + audio. Uso: python montaje.py carpeta salida.mp4 [crf]
Textos entre y=200 y y=1450. Subtitulos de 3 palabras como maximo, con la dicha en amarillo."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

A = Path(__file__).parent
PL = json.load(open(A / 'planos.json'))
W, H, FPS, DUR = 1080, 1920, 30, round(PL['dur'] * 30) / 30
IN = {n: a for n, a, b in PL['planos']}
FI = {n: b for n, a, b in PL['planos']}
TT = str(A.parent / 'mont.ttf')
GRUPOS = [["WHAT HAPPENS", "IF LIGHTNING", "HITS YOU?"], ["WELL,", "CONGRATULATIONS!", "THAT'S ONE IN", "FIFTEEN THOUSAND."],
          ["THE AIR", "IT TOUCHES", "GETS FIVE TIMES", "HOTTER THAN", "THE SURFACE", "OF THE SUN."], ["BUT PART OF", "THE BOLT", "JUST SLIDES", "OVER YOUR SKIN."],
          ["YOUR SWEAT", "TURNS TO STEAM,", "AND YOUR SHOES", "CAN FLY", "RIGHT OFF."], ["YOU MIGHT", "EVEN GET", "A FREE TATTOO."],
          ["AND NINE", "OUT OF TEN", "PEOPLE SURVIVE!"], ["ONE PARK RANGER", "GOT HIT", "SEVEN TIMES."], ["ONCE...", "WHILE HE WAS", "INSIDE."],
          ["SO WHEN YOU", "HEAR THUNDER,", "GO INDOORS.", "OR YOU'LL", "FIND OUT..."]]
pal = json.load(open(A / 'palabras.json'))
subs, i = [], 0
for fr, gs in enumerate(GRUPOS, 1):
    for x in gs:
        ws = x.split()
        p = pal[i:i + len(ws)]
        assert len(ws) <= 3 and all(q['frase'] == fr for q in p), (x, p)
        for a, b in zip(ws, p):
            assert ''.join(c for c in a.lower() if c.isalpha()) == ''.join(c for c in b['palabra'].lower() if c.isalpha()), (a, b)
        subs.append([ws, [q['inicio'] for q in p], p[-1]['fin']])
        i += len(ws)
assert i == len(pal)
for a, b in zip(subs, subs[1:]):
    a[2] = b[1][0] if b[1][0] - a[2] < .35 else a[2] + .12


def w(fr, p):
    return [q for q in pal if q['frase'] == fr and q['palabra'].lower() == p.lower()][0]['inicio']


# texto grande, texto chico, inicio, fin, y
DATOS = [("1 in 15,300", "lifetime odds in the U.S.", w(2, 'one'), FI['2b'], 330), ("50,000 \u00b0F", "about 28,000 \u00b0C", w(3, 'five'), FI['3b'], 330)]
A8, B8 = w(8, 'hit') - .12, FI['8'] - .28
T8 = [A8 + (B8 - A8) * i / 6 for i in range(7)] + [FI['8']]
DATOS += [(str(i + 1), "", T8[i], T8[i + 1], 330) for i in range(7)]
NOTAS = [("3D animation. Don't try this.", IN['3a'] + .1, IN['3b'] - .05), ("Lichtenberg figure  |  Temporary", IN['6'] + .4, FI['6']),
         ("Many are left with lasting injuries", w(7, 'survive') - .5, FI['7']), ("Guinness World Record", IN['8'] + .1, A8 - .05)]
_f = {}


def fuente(s):
    return _f.setdefault(s, ImageFont.truetype(TT, s))


def texto(im, s, x, y, tam, color, borde=None, alfa=255):
    """x, y = centro; con sombra y borde negro"""
    borde = tam // 9 if borde is None else borde
    capa = Image.new('RGBA', im.size)
    ImageDraw.Draw(capa).text((x, y), s, font=fuente(tam), fill=color + (alfa,), stroke_width=borde, stroke_fill=(0, 0, 0, alfa), anchor='mm')
    im.alpha_composite(capa)


def brillo(im):
    """halo de los rayos: lo muy claro y azulado se desenfoca y se suma"""
    p = np.asarray(im.convert('RGB').resize((W // 4, H // 4), Image.BOX)).astype(np.float32)
    k = np.clip((p.min(2) - 243) / 10, 0, 1)
    if k.max() == 0:
        return im
    L = Image.fromarray((k * 255).astype(np.uint8))
    s = sum(np.asarray(L.filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.BILINEAR)).astype(np.float32) * c for r, c in ((3, .45), (10, .55), (30, .7)))
    b = np.asarray(im.convert('RGB')).astype(np.float32)
    s = np.minimum(s, 170)[..., None] * np.array([.50, .66, 1.], np.float32)
    return Image.fromarray((255 - (255 - b) * (1 - s / 255)).clip(0, 255).astype(np.uint8)).convert('RGBA')


def pinta(t):
    im = Image.new('RGBA', (W, H))
    for ws, ini, fin in subs:
        if ini[0] <= t < fin:
            k = min(1, (t - ini[0]) / .10)
            tam = int(92 * (.82 + .18 * (1 - (1 - k) ** 3)))
            f = fuente(tam)
            while sum(f.getlength(w) for w in ws) + (len(ws) - 1) * tam * .3 > 960:
                tam -= 3
                f = fuente(tam)
            an = [f.getlength(w) for w in ws]
            esp = tam * .3
            x = W / 2 - (sum(an) + esp * (len(ws) - 1)) / 2
            j = max(n for n, a in enumerate(ini) if a <= t)
            for n, w in enumerate(ws):
                texto(im, w, x + an[n] / 2, 1350, tam, (255, 221, 0) if n == j else (255, 255, 255))
                x += an[n] + esp
            break
    for g, c, a, b, y in DATOS:
        if a <= t < b:
            k = min(1, (t - a) / .16)
            e = 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2
            al = int(255 * min(1, (b - t) / .1))
            texto(im, g, W / 2, y, max(20, int((170 if len(g) < 6 else 140) * e)), (255, 255, 255), alfa=al)
            texto(im, c, W / 2, y + 125, 50, (255, 255, 255), 5, al)
    for s, a, b in NOTAS:
        if a <= t < b:
            texto(im, s, W / 2, 240, 42, (255, 255, 255), 5, int(215 * min(1, (t - a) / .2, (b - t) / .2)))
    return im


if __name__ == '__main__':
    car, sal = Path(sys.argv[1]), sys.argv[2]
    crf = sys.argv[3] if len(sys.argv) > 3 else '18'
    n = round(DUR * FPS)
    faltan = [f for f in range(n) if not (car / f'{f:05}.png').exists()]
    assert not faltan, f'faltan {len(faltan)} fotogramas: {faltan[:8]}'
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', str(A / 'mezcla.wav'), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '48000',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
                          '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart',
                          '-t', str(DUR), sal], stdin=subprocess.PIPE)
    for f in range(n):
        im = Image.open(car / f'{f:05}.png').convert('RGBA')
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        im = brillo(im)
        im.alpha_composite(pinta(f / FPS))
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close()
    assert p.wait() == 0
    print('listo', sal, round(Path(sal).stat().st_size / 1e6, 1), 'MB')

"""Une fotogramas + textos + audio. Uso: python montaje.py carpeta salida.mp4 [crf]
Textos entre y=200 y y=1450. Subtitulos de 3 palabras como maximo, con la dicha en amarillo."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

A = Path(__file__).parent
W, H, FPS, DUR = 1080, 1920, 30, 27.4
TT = str(A.parent / 'mont.ttf')
GRUPOS = [["ALL OF", "EARTH'S WATER", "FITS IN", "THIS BALL"], ["EVERY OCEAN.", "ALL THE ICE.", "EVEN THE WATER", "IN YOU!"],
          ["PEEL IT OFF,", "AND OUR PLANET", "GOES BONE DRY."], ["JUST", "EIGHT HUNDRED SIXTY", "MILES WIDE."],
          ["THE MOON", "COULD HOLD", "FIFTEEN OF THEM!"], ["BUT", "NINETY SEVEN PERCENT", "OF IT", "IS OCEAN."],
          ["SO KEEP ONLY", "THE FRESH LAKES", "AND RIVERS."], ["AND YOU GET...", "THIS."], ["THIRTY FIVE", "MILES WIDE."],
          ["MOST OF", "THE WATER", "WE NEED", "EVERY DAY", "COMES FROM", "THAT TINY DROP."], ["BIG BALL.", "BUT WE LIVE", "OFF THE DROP."]]
# texto grande, texto chico, inicio, fin, y
DATOS = [("860 mi", "1,385 km wide", 9.55, 10.42, 330), ("x15", "by volume", 11.62, 12.95, 1120), ("97%", "ocean", 13.60, 15.25, 330),
         ("35 mi", "56 km wide", 20.77, 21.72, 330)]
NOTAS = [("Relief exaggerated", .3, 2.15), ("Illustration", 5.8, 8.25), ("Relief exaggerated", 8.4, 9.45),
         ("True scale  |  Relief exaggerated", 19.45, 20.70), ("True scale  |  Relief exaggerated", 21.85, 26.9)]

pal = json.load(open(A / 'palabras_A.json', encoding='utf-8-sig'))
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
_f = {}


def fuente(s):
    return _f.setdefault(s, ImageFont.truetype(TT, s))


def texto(im, s, x, y, tam, color, borde=None, alfa=255):
    """x, y = centro; con sombra y borde negro"""
    borde = tam // 9 if borde is None else borde
    capa = Image.new('RGBA', im.size)
    ImageDraw.Draw(capa).text((x, y), s, font=fuente(tam), fill=color + (alfa,), stroke_width=borde, stroke_fill=(0, 0, 0, alfa), anchor='mm')
    im.alpha_composite(capa)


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
                texto(im, w, x + an[n] / 2, 1165 if t >= 24.95 else 1350, tam, (255, 221, 0) if n == j else (255, 255, 255))
                x += an[n] + esp
            break
    for g, c, a, b, y in DATOS:
        if a <= t < b:
            k = min(1, (t - a) / .16)
            e = 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2
            al = int(255 * min(1, (b - t) / .1))
            texto(im, g, W / 2, y, max(20, int(170 * e)), (255, 255, 255), alfa=al)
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
        im.alpha_composite(pinta(f / FPS))
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close()
    assert p.wait() == 0
    print('listo', sal, round(Path(sal).stat().st_size / 1e6, 1), 'MB')

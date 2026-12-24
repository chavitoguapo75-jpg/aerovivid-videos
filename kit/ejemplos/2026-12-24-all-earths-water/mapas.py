"""Prepara los mapas de la Tierra seca a partir de los archivos de la NASA."""
from pathlib import Path

import cv2
import numpy as np

T = Path(__file__).parent / 'texturas'
N, S = T / 'nasa', T / 'mapas'
S.mkdir(exist_ok=True)
cv2.setNumThreads(8)
W, H = 10800, 5400


def leer(n, f=cv2.IMREAD_COLOR):
    a = cv2.imdecode(np.fromfile(str(N / n), np.uint8), f)
    assert a is not None, n
    return a


def suave(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rampa(x, puntos):
    xs = [p[0] for p in puntos]
    return np.stack([np.interp(x, xs, [p[1][k] for p in puntos]) for k in range(3)], -1).astype(np.float32)


# alturas en metros; el promedio al reducir y un desenfoque leve quitan los escalones de 8 bits
b = cv2.resize(leer('gebco_08_rev_bath_21600x10800.jpg', 0), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
e = cv2.resize(leer('gebco_08_rev_elev_21600x10800.jpg', 0), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
print('bath', b.min(), b.max(), 'elev', e.min(), e.max())
mar = suave(255 - b, 2, 5)
prof = (255 - b) / 255 * 8000
alt = np.maximum(e - 1, 0) / 254 * 6400
h = np.where(mar > .5, -prof, alt).astype(np.float32)
h = cv2.GaussianBlur(h, (0, 0), 1.3)
np.save(S / 'altura.npy', h.astype(np.float16))
np.save(S / 'mar.npy', (mar * 255).astype(np.uint8))

# color (BGR). Fondo marino: sal clara en lo somero, barro y basalto en lo profundo
rng = np.random.default_rng(3)
ruido = np.zeros((H, W), np.float32)
for k, am in ((45, .5), (180, .3), (900, .2), (2700, .15)):
    r = rng.standard_normal((k, k * 2)).astype(np.float32)
    ruido += am * cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC)
fondo = rampa(prof + ruido * 350, [(0, (150, 178, 198)), (250, (128, 160, 184)), (1500, (88, 116, 142)),
                                   (3500, (66, 88, 110)), (5500, (48, 63, 80)), (8000, (30, 38, 50))])
c = cv2.resize(leer('world.200408.3x21600x10800.jpg'), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
lum = c.mean(-1)
hielo = suave(c.min(-1), 120, 185)[..., None]
azul = (suave(c[..., 0] - c[..., 2], 4, 22) * suave(110 - lum, 0, 40))
azul = np.maximum(azul, suave(30 - lum, 0, 9))[..., None]
seco = c * .72 + lum[..., None] * np.array([.62, .92, 1.12], np.float32) * .28 + 6
roca = np.array([92, 108, 122], np.float32) * (1 + .12 * ruido[..., None])
verde = np.clip((c[..., 1] - np.maximum(c[..., 0], c[..., 2]) + 14) / 26, 0, 1)[..., None]
pasto = np.array([80, 110, 138], np.float32) * (.55 + lum[..., None] / 105)
seco = seco * (1 - .68 * verde) + pasto * .68 * verde
seco = seco * (1 - hielo) + roca * hielo
seco = seco * (1 - azul) + np.array([112, 142, 165], np.float32) * azul
col = seco * (1 - mar[..., None]) + fondo * mar[..., None]
# sombreado suave de relieve para que se lea el terreno desde lejos
gy, gx = np.gradient(cv2.GaussianBlur(h, (0, 0), 2))
col *= np.clip(1 + (gx * .8 + gy * .8)[..., None] / 260, .72, 1.28)
cv2.imencode('.jpg', np.clip(col, 0, 255).astype(np.uint8), [1, 95])[1].tofile(str(S / 'tierra_seca.jpg'))
cv2.imencode('.jpg', cv2.resize(leer('world.topo.bathy.200408.3x21600x10800.jpg'), (W, H), interpolation=cv2.INTER_AREA), [1, 95])[1].tofile(str(S / 'tierra_mojada.jpg'))
v = np.hstack([cv2.resize(np.clip(col, 0, 255).astype(np.uint8), (1200, 600))])
cv2.imencode('.jpg', v)[1].tofile(str(S / 'vista.jpg'))

l = leer('ldem_16_uint.tif', cv2.IMREAD_UNCHANGED)
print('luna', l.shape, l.dtype, l.min(), l.max())
np.save(S / 'luna_altura.npy', (l.astype(np.float32) * .5 - 10000).astype(np.float32))
m = leer('lroc_color_16bit_srgb_4k.tif', cv2.IMREAD_UNCHANGED)
print('color luna', m.shape, m.dtype)
cv2.imencode('.jpg', (m[..., :3] / 256).astype(np.uint8) if m.dtype == np.uint16 else m[..., :3], [1, 96])[1].tofile(str(S / 'luna.jpg'))

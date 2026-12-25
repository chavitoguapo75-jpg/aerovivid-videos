"""Figura de Lichtenberg propia (crecimiento fractal). R = trazo, G = orden de aparicion"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
g = np.random.default_rng(12)
W, H = 2048, 2048
a, b = Image.new('L', (W, H)), Image.new('L', (W, H), 255)
da, db = ImageDraw.Draw(a), ImageDraw.Draw(b)
def rama(x, y, ang, L, w, t, niv):
    n = int(L/9); d0 = ang
    for i in range(n):
        d0 += g.normal()*.17 + (ang-d0)*.10
        x2, y2 = x+9*np.cos(d0), y+9*np.sin(d0)
        ww = max(1.5, w*(1-.7*i/n)); t += 9/2300
        da.line([(x, y), (x2, y2)], fill=int(255*min(1, .45+ww/9)), width=int(round(ww)))
        db.line([(x, y), (x2, y2)], fill=int(min(250, 255*t)), width=int(ww)+14)
        x, y = x2, y2
        if niv < 5 and g.random() < (.20, .20, .17, .13, .08)[niv]:
            rama(x, y, d0+g.choice((-1, 1))*g.uniform(.45, .95), L*g.uniform(.25, .55)*(1-.5*i/n), ww*.62, t, niv+1)
for s in (-.35, 0, .32): rama(1024+90*s, 60, np.pi/2+s*.55, 1750*(1-abs(s)*.5), 13, .02, 0)
Image.merge('RGB', (a.filter(ImageFilter.GaussianBlur(1.6)), b, b)).save('figura.png')

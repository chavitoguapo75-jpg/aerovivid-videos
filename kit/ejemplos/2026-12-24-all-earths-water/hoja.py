"""Hoja de revision: python hoja.py carpeta salida.jpg [ancho] [e01,e02...]"""
import sys
from pathlib import Path

from PIL import Image

c, s = Path(sys.argv[1]), sys.argv[2]
w = int(sys.argv[3]) if len(sys.argv) > 3 else 360
f = [c / (x + '.png') for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else sorted(c.glob('e*.png'))
cols = min(len(f), 4)
h = w * 16 // 9
o = Image.new('RGB', (cols * w, -(-len(f) // cols) * h))
for i, x in enumerate(f):
    o.paste(Image.open(x).convert('RGB').resize((w, h), Image.LANCZOS), (i % cols * w, i // cols * h))
o.save(s, quality=92)

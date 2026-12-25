"""python hoja.py carpeta salida.jpg [ancho] [columnas]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
f=sorted(x for x in Path(sys.argv[1]).glob('0*.png')); w=int(sys.argv[3]) if len(sys.argv)>3 else 270; c=int(sys.argv[4]) if len(sys.argv)>4 else 7; h=w*16//9
o=Image.new('RGB',(min(c,len(f))*w,-(-len(f)//c)*h)); d=ImageDraw.Draw(o)
for i,x in enumerate(f):
    o.paste(Image.open(x).convert('RGB').resize((w,h)),(i%c*w,i//c*h)); d.text((i%c*w+5,i//c*h+4),x.stem[-3:],fill=(255,255,0))
o.save(sys.argv[2],quality=88)

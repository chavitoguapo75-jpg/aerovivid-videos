"""quita solo las estrellas (motas de pocos pixeles) del cielo"""
import bpy, numpy as np
from pathlib import Path
T=Path(__file__).parent/'texturas'
im=bpy.data.images.load(str(T/'kloppenheim_07_puresky.hdr')); W,H=im.size
p=np.empty(W*H*4,np.float32); im.pixels.foreach_get(p); p=p.reshape(H,W,4)
def anillo(a,r): return np.stack([np.roll(a,(int(round(r*np.sin(t))),int(round(r*np.cos(t)))),(0,1)) for t in np.arange(8)*np.pi/4])
l=p[...,:3].mean(2); A=anillo(l,5)
m=l>A.max(0)*1.04
for _ in range(2): m=m|np.roll(m,1,0)|np.roll(m,-1,0)|np.roll(m,1,1)|np.roll(m,-1,1)
r=np.stack([np.median(anillo(p[...,c],6),0) for c in range(3)],-1)
k=m.astype(np.float32)
k=sum(np.roll(k,(a,b),(0,1)) for a in (-1,0,1) for b in (-1,0,1))/9
p[...,:3]=p[...,:3]*(1-k[...,None])+r*k[...,None]
o=bpy.data.images.new('c',W,H,float_buffer=True); o.pixels.foreach_set(p.ravel()); o.filepath_raw=str(T/'cielo.exr'); o.file_format='OPEN_EXR'; o.save(); print('PIX',m.mean())

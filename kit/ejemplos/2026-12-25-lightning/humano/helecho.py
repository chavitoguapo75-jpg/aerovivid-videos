"""figura de Lichtenberg tipo helecho. R = trazo, G = orden de aparicion (0 codo, 1 muneca)"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
W,H=1024,2048; g=np.random.default_rng(12)
tr=Image.new('L',(W*2,H*2)); od=Image.new('L',(W*2,H*2),255); d,e=ImageDraw.Draw(tr),ImageDraw.Draw(od)
def rama(x,y,a,L,gr,n,t0,lado=0):
    s=0; paso=9; cu=g.uniform(-.0012,.0012); prox=g.uniform(.10,.16)*L if n else 1e9; k=1 if g.random()<.5 else -1
    while s<L:
        a+=cu*paso+g.normal()*.055
        x2,y2=x+math.cos(a)*paso,y-math.sin(a)*paso
        f=s/L; w=max(1.3,gr*(1-.75*f)); c=int(255*(1-.45*f))
        t=min(1,t0+s/1650)
        d.line([(x*2,y*2),(x2*2,y2*2)],fill=c,width=max(2,round(w*2)))
        e.line([(x*2,y*2),(x2*2,y2*2)],fill=int(t*250),width=round(w*2)+26)
        x,y=x2,y2; s+=paso
        if s>=prox:
            l=L*(.42 if n==3 else .40)*(1-.62*f)*g.uniform(.7,1.2)
            if l>26: rama(x,y,a+k*g.uniform(.62,.95),l,w*.62,n-1,t)
            k=-k; prox=s+max(24,g.uniform(.045,.085)*L)
rama(500,1900,math.pi/2+.05,1700,8.5,3,0)
rama(500,1720,math.pi/2+.55,700,5.5,2,.10); rama(505,1500,math.pi/2-.5,760,5.5,2,.22)
R=tr.resize((W,H),Image.LANCZOS); G=od.resize((W,H),Image.BOX)
halo=R.filter(ImageFilter.GaussianBlur(7)); R=Image.fromarray(np.clip(np.asarray(R)*.95+np.asarray(halo)*.45,0,255).astype(np.uint8))
Image.merge('RGB',(R,G,R)).save('helecho.png'); R.resize((512,1024)).save('hel.jpg')

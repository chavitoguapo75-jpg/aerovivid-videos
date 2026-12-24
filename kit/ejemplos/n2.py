import sys
import carto
from carto import *
from n4 import bit,so,rr,L,rays
OFF=.12;T=[(a+OFF,b+OFF) for a,b in json.load(open('n2.json'))];END=T[-1][1]+1.15
PH=["THE SAHARA DESERT","IS FEEDING THE AMAZON RAINFOREST!","IT STARTS IN CHAD","IN A DRIED-UP ANCIENT LAKE FULL OF TINY DEAD ORGANISMS","THEIR REMAINS ARE LOADED WITH PHOSPHORUS!","BASICALLY... PLANT FOOD!","WIND LIFTS THE DUST","AND CARRIES IT ACROSS THE ATLANTIC!","ABOUT 1,600 MILES!","AROUND 27 MILLION TONS","LAND ON THE AMAZON IN AN AVERAGE YEAR!","IT BRINGS ABOUT AS MUCH PHOSPHORUS","AS THE RAIN WASHES AWAY","SO ONE OF THE DRIEST PLACES ON EARTH","HELPS KEEP THE GREENEST ONE ALIVE!"]
cut=[0,T[3][0]-.1,T[6][0]-.12,T[9][0]-.12,T[13][0]-.12,99]
def biome(sc):
    h,w=sc.h,sc.w;a=sc.base;lo=(np.arange(w)-w/2)/sc.z+sc.lon;m=sc.my-(np.arange(h)-h/2)/sc.z;la=np.degrees(2*np.arctan(np.exp(np.radians(m)))-math.pi/2);LO,LA=np.meshgrid(lo,la)
    M=cairo.ImageSurface(cairo.FORMAT_A8,w,h);c=cairo.Context(M)
    for n,P in sc.vis.items():path(c,P,sc.f)
    c.set_fill_rule(cairo.FILL_RULE_WINDING);c.fill();g=np.frombuffer(M.get_data(),np.uint8).reshape(h,M.get_stride())[:,:w].astype(np.float32)/255
    r=np.random.default_rng(6);N=sum(cv2.resize(cv2.GaussianBlur(r.normal(0,1,(h//q,w//q)).astype(np.float32),(0,0),2),(w,h),interpolation=cv2.INTER_CUBIC)*k for q,k in((40,5.),(12,2.),(4,.8)))
    sm=lambda x:1/(1+np.exp(-np.clip(x,-30,30)))
    sah=sm((LA-15.2+N*1.1)*1.6)*sm((33.5-LA+N*.7)*1.6)*sm((LO+20)*3)*sm((60-LO)*1.0)*sm((LO+20)*2);ama=sm((1-((LO+62)/15)**2-((LA+4)/9.5)**2+N*.10)*9)*(LO<-40)
    B=lambda b,g_,r_:np.array([b,g_,r_],np.float32);land=B(98,176,150)+N[...,None]*B(4,7,5);land=land*(1-sm((LA-52+N)*.35))[...,None]+B(206,220,214)*sm((LA-52+N)*.35)[...,None]
    dune=np.sin((LA*5+np.sin(LO*1.3)*1.2+N*.5)*1.6);S_=B(98,190,244)+dune[...,None]*B(12,14,9)+N[...,None]*B(6,6,4)
    tr=cv2.GaussianBlur(r.normal(0,1,(h,w)).astype(np.float32),(0,0),5);tr/=tr.std();A_=B(52,138,38)+np.clip(tr,-1.5,2)[...,None]*B(12,26,14)
    q=land*(1-sah[...,None])+S_*sah[...,None];q=q*(1-ama[...,None])+A_*ama[...,None];gy=cv2.GaussianBlur(g,(0,0),5);q+=((gy-np.roll(gy,-7,0))*120)[...,None]
    G_=g[...,None];a[...,:3]=np.clip(a[...,:3]*(1-G_)+q*G_,0,255);c=sc.ctx(a)
    for n,P in sc.vis.items():path(c,P,sc.f)
    c.set_source_rgba(1,1,1,.16);c.set_line_width(2);c.stroke();sc.cv=None;sc.alive=None
pt=lambda c,n,s:c.set_source_rgb(.6,.7,.4)
SA=Scene(-16,5,122,(),1.3,paint=pt);biome(SA);SB=Scene(10,17,60,(),1.9,paint=pt,ext=16);biome(SB)
def track(u):return 17-79*u,17+5*np.sin(u*3.1)*(1-u)-21*u**1.6
R=np.random.default_rng(5);NP=520;ph,jx,jy,js=R.random(NP),R.normal(0,1,NP),R.normal(0,1,NP),R.uniform(.5,1.5,NP)
def blob(r,col,al):
    n=int(r*2+4);y,x=np.mgrid[0:n,0:n]-n/2+.5;v=np.clip(1-np.hypot(x,y)/r,0,1)**.8*al;o=np.zeros((n,n,4),np.uint8);o[...,3]=v*255
    for k in range(3):o[...,k]=v*col[2-k]
    return o
DB=[blob(r,c,a) for r,c,a in((26,(255,214,130),.55),(40,(250,196,110),.42),(16,(255,236,180),.9),(9,(255,250,225),1))]
def dust(f,sc,t,lead=1,amt=1):
    u=((ph+t*.17)%1)*lead;lo,la=track(u);k=max(.6,min(2.2,sc.k_*sc.z/9))
    for q in range(int(NP*amt)):
        if u[q]<.004:continue
        x,y=sc.xy(lo[q]+jx[q]*2.0,la[q]+jy[q]*(1.0+2.8*u[q]))
        if -60<x<W+60 and -60<y<H+60:b=DB[0 if q%4==0 else 1 if q%4==1 else 2 if q%4==2 else 3];blit_tf(f,b,x,y,k*js[q],0,min(1,u[q]*14))
def bgfill(a,b,cy=820):
    y,x=np.mgrid[0:H,0:W].astype(np.float32);d=np.clip(np.hypot(x-W/2,(y-cy)*.8)/1150,0,1)[...,None];o=np.full((H,W,4),255,np.uint8);o[...,:3]=np.clip((np.array(a[::-1],np.float32)*(1-d)+np.array(b[::-1],np.float32)*d)*255,0,255);return o
SKYD=bgfill((1,.90,.66),(.98,.66,.34),300);SKYF=bgfill((.72,.92,1),(.30,.66,.93),300)
def diatom(c,x,y,s,r,k,t,g):
    c.save();c.translate(x,y);c.rotate(r);c.scale(s,s);col=L((.95,.92,.84),(.36,.88,.42),g);dk=L((.72,.66,.56),(.12,.58,.26),g)
    if k==0:
        ell(c,0,0,60,60);so(c,col,9)
        for q in range(8):a=q*.785;c.move_to(math.cos(a)*42,math.sin(a)*42);c.line_to(math.cos(a)*54,math.sin(a)*54)
    elif k==1:
        ell(c,0,0,82,36);so(c,col,9)
        for q in range(-3,4):c.move_to(q*19,-28+abs(q)*4);c.line_to(q*19,-18+abs(q)*2);c.move_to(q*19,28-abs(q)*4);c.line_to(q*19,18-abs(q)*2)
    else:
        rr(c,-34,-66,68,132,30);so(c,col,9)
        for q in range(-2,3):c.move_to(-28,q*22);c.line_to(-16,q*22);c.move_to(28,q*22);c.line_to(16,q*22)
    c.set_source_rgb(*dk);c.set_line_width(6);c.stroke();c.rotate(-r)
    if g<.5:
        c.set_source_rgb(*K);c.set_line_width(6)
        for sx in(-14,14):
            for d in(-1,1):c.move_to(sx-6,-6*d-2);c.line_to(sx+6,6*d-2)
        c.stroke();c.arc(0,20,8,3.4,6.0);c.stroke()
    else:face(c,0,-4,.62,'happy',t)
    c.restore()
DI=[(150+(i%4)*262+(i//4%2)*-40+R.uniform(-18,18),735+(i//4)*165+R.uniform(-16,16),R.uniform(.78,1.05),R.uniform(-.6,.6),i%3) for i in range(12)]
def lake(t):
    f=SKYD.copy();c=ctx(f);g0=T[4][0]+.35;c.save()
    ell(c,850,330,95,95);c.set_source_rgb(1,.97,.80);c.fill()
    for k,(y,cl) in enumerate(((560,(.95,.74,.42)),(590,(.90,.66,.34)))):
        c.move_to(-20,y)
        for x in range(-20,W+40,20):c.line_to(x,y-34*math.sin(x*.006+k*2+t*.1))
        c.line_to(W+20,700);c.line_to(-20,700);c.close_path();c.set_source_rgb(*cl);c.fill()
    c.rectangle(-10,610,W+20,H);so(c,(.62,.42,.27),12);c.rectangle(-10,616,W+20,26);c.set_source_rgb(.84,.62,.38);c.fill()
    r=np.random.default_rng(2)
    for _ in range(60):ell(c,r.uniform(0,W),r.uniform(680,H),r.uniform(8,30),r.uniform(5,14));c.set_source_rgba(.42,.27,.16,.35);c.fill()
    for i,(x,y,s,ro,k) in enumerate(DI):
        g=ease((t-g0-i*.05)/.2);en=out((t-cut[1]-.15-i*.05)/.2)
        if en>0:diatom(c,x,y+math.sin(t*2.6+i)*6,s*en*(1+.35*math.sin(3.14*g)),ro+math.sin(t*1.7+i)*.12,k,t+i*.2,g)
    p=out((t-T[5][0]-.12)/.45)
    if p>.01:
        c.set_line_cap(cairo.LINE_CAP_ROUND);h=170*p;c.move_to(540,616);c.curve_to(520,616-h*.4,560,616-h*.7,540,616-h);c.set_source_rgb(*K);c.set_line_width(36);c.stroke_preserve();c.set_source_rgb(.30,.78,.32);c.set_line_width(18);c.stroke()
        for sx in(-1,1):
            c.save();c.translate(540,616-h);c.scale(sx*p,p);c.rotate(-.25+math.sin(t*6)*.06);c.move_to(0,0);c.curve_to(40,-90,140,-90,170,-40);c.curve_to(130,30,50,40,0,0);c.close_path();so(c,(.36,.86,.36),12);c.restore()
        face(c,540,616-h-6,1.1*p,'happy',t)
    c.restore();c=None
    if t<g0:put(f,"DEAD LAKE",W/2,300,120,(255,255,255),out((t-cut[1])/.15))
    elif t<T[5][0]:put(f,"PHOSPHORUS!",W/2,300,118,(120,245,130),out((t-g0)/.15)*(1+.02*math.sin(t*14)),-3)
    else:put(f,"PLANT FOOD!",W/2,235,124,YEL,out((t-T[5][0])/.15),3)
    return f
TR=[(x,R.uniform(.85,1.2),R.integers(0,3)) for x in range(-20,1140,150)]
def tree(c,x,y,s,k,t,fc=None):
    c.save();c.translate(x,y);c.scale(s,s);c.rotate(math.sin(t*1.8+x)*.015);c.move_to(-26,0);c.line_to(-18,-330);c.line_to(18,-330);c.line_to(26,0);c.close_path();so(c,(.52,.34,.22),11);G_=((.24,.70,.30),(.18,.60,.30),(.34,.76,.30))[k]
    B=[(-80,-350,80),(80,-350,80),(0,-440,98),(-50,-410,80),(56,-410,82),(0,-350,92)]
    for a,b,q in B:ell(c,a,b,q+10,q+10)
    c.set_source_rgb(*K);c.fill()
    for a,b,q in B:ell(c,a,b,q,q)
    c.set_source_rgb(*[v*.74 for v in G_]);c.fill()
    for a,b,q in B:ell(c,a-5,b-13,q-8,q-9)
    c.set_source_rgb(*G_);c.fill()
    if fc:face(c,0,-385,1.25,fc,t)
    c.restore()
def forest(t):
    f=SKYF.copy();c=ctx(f);wet=ease((t-T[12][0]+.1)/.4)
    if wet:c.rectangle(0,0,W,H);c.set_source_rgba(.10,.18,.36,.42*wet);c.fill()
    for x,s,k in TR:c.save();tree(c,x+75,1090,s*1.0,1,t);c.restore()
    c.rectangle(0,820,W,300);c.set_source_rgba(.45,.80,.70,.28);c.fill()
    c.rectangle(-10,1150,W+20,H);so(c,(.45,.28,.18),12);c.rectangle(-10,1154,W+20,34);c.set_source_rgb(.36,.78,.32);c.fill()
    for j,(x,s) in enumerate(((190,1.05),(540,1.28),(890,1.05))):tree(c,x,1165,s*out((t-cut[3]-j*.06)/.25),(0,2,0)[j],t+j,'happy' if t<T[12][0] or t>T[12][1]+.05 else 'worry')
    c=None;a=min(1,(t-cut[3])/.4)
    for q in range(150):
        v=(ph[q]+t*(.13+.08*js[q]/1.5))%1;x=(q*83.7+math.sin(t*1.5+q)*40+v*-160)%(W+80)-40;y=-40+v*1230;blit_tf(f,DB[q%4],x,y,.55*js[q]+.25,0,a*(1-.55*wet))
    if wet:
        c=ctx(f);c.set_source_rgba(.45,.70,1,.85*wet);c.set_line_width(8);c.set_line_cap(cairo.LINE_CAP_ROUND)
        for q in range(70):v=(ph[q]*3+t*1.9)%1;x=(q*131)%W;y=v*1190;c.move_to(x,y);c.line_to(x-10,y+48)
        c.stroke();c=None
    if t<T[11][0]-.1:
        k=ease((t-T[9][0])/(T[9][1]-T[9][0]));put(f,f"{int(27e6*k):,}",W/2,270,146,YEL,1+(.12*max(0,1-(t-T[9][1])/.15) if t>T[9][1] else 0));put(f,"TONS A YEAR",W/2,385,66)
    else:
        c=ctx(f);a=ease((t-T[11][0])/.7);b=ease((t-T[12][0])/.7);rr(c,110,205,860,270,40);so(c,(1,1,1),13)
        for y,v,cl in((285,a,(1,.74,.20)),(410,b,(.28,.56,1))):
            rr(c,420,y-34,510,68,34);c.set_source_rgb(.87,.89,.94);c.fill()
            if v>.02:rr(c,420,y-34,max(68,510*v*.96),68,34);so(c,cl,8)
        c=None;put(f,"DUST +",262,285,58,(255,206,70));put(f,"RAIN -",262,410,58,(130,180,255))
        if t>T[12][1]-.1:put(f,"ABOUT EVEN!",W/2,560,100,(120,245,130),out((t-T[12][1]+.1)/.15),-3)
    return f
def frame(t):
    i=next(k for k in range(5) if cut[k]<=t<cut[k+1]);u=t-cut[i]
    if i==1:f=lake(t)
    elif i==3:f=forest(t)
    else:
        if i==0:
            if t<T[2][0]-.1:sc=SA;f=sc.view((),-21,6-1*u,1+.03*u)
            else:v=ease((t-T[2][0]+.1)/.5);sc=SB;f=sc.view((),6+11*v,15+2*v,1+1.0*v+.05*(t-T[2][0]))
        elif i==2:
            v=ease((t-T[6][1])/(T[8][0]+.1-T[6][1]));w_=ease((t-T[8][0])/.6);sc=SA;x=8-46*v;f=sc.view((),x+17*w_,13-9*v,1.95-.35*v-.52*w_)
        else:sc=SA;f=sc.view((),-21,5,1.12-.06*min(1,u/3))
        if i==0 and t<T[2][0]-.1:
            dust(f,sc,t,ease(t/1.1))
        elif i==2:dust(f,sc,t,max(.03,ease((t-T[6][0]+.05)/(T[8][1]-T[6][0]))))
        elif i==4:dust(f,sc,t)
        c=ctx(f);k=sc.k_
        if sc is SA:
            sm=1.75*k*(.8 if i==2 else 1);a=sc.xy(6,24);b=sc.xy(-61,-5.5);hop=abs(math.sin(t*7))*9
            face(c,a[0],a[1]-hop,sm,'cool' if i==0 else 'smug' if i==2 else 'happy',t,(-.8,.3));face(c,b[0],b[1]-hop,sm*.9,'happy' if i!=0 or t>T[1][0]+.3 else 'worry',t+.4,(.8,-.3))
        else:
            v=out((t-T[2][0]-.35)/.25);x,y=sc.xy(17,17)
            if v>0:
                y-=abs(math.sin(t*6))*18;c.save();c.translate(x,y);c.scale(v,v);c.move_to(0,0);c.curve_to(-30,-70,-95,-110,-95,-185);c.arc(0,-185,95,3.1416,6.2832);c.curve_to(95,-110,30,-70,0,0);c.close_path();so(c,(.95,.22,.26),13);ell(c,0,-185,40,40);so(c,(1,1,1),9);c.restore()
        c=None
        if i==0 and t<T[2][0]-.1:put(f,"DESERT",815,560,92,YEL,out((t-.1)/.15),4);(t>T[1][0]+.15) and put(f,"FEEDS",W/2,300,130,(255,255,255),out((t-T[1][0]-.15)/.15));(t>T[1][0]+.5) and put(f,"JUNGLE",300,1165,92,(130,245,130),out((t-T[1][0]-.5)/.15),-4)
        if i==0 and t>T[2][0]+.4:put(f,"CHAD",W/2,330,170,(255,255,255),out((t-T[2][0]-.4)/.14))
        if i==2:
            m=int(1600*ease((t-T[6][0])/(T[8][1]-.25-T[6][0])));put(f,f"{m:,} MILES",W/2,300,124,YEL)
        if i==4:put(f,"DRY" if t<T[14][0] else "ALIVE!",(790 if t<T[14][0] else 330),(520 if t<T[14][0] else 1170),120,YEL if t<T[14][0] else (130,245,130),out((t-(T[13][0] if t<T[14][0] else T[14][0]))/.15),-4)
    captions(f,T,PH,t,1330)
    a=min(abs(t-x) for x in cut[1:-1]+[T[2][0]-.1])
    if a<.07:f[...,:3]=cv2.addWeighted(f[...,:3],.45+.55*a/.07,np.full_like(f[...,:3],255),.55*(1-a/.07),0)
    return f
def audio():
    m=Mix(END);m.music(0,END-.5,120,(57,60,53,55))
    for x in cut[1:-1]+[T[2][0]-.1]:m.whoosh(x)
    m.pop(.1,.2);m.pop(T[1][0]+.15,.2,500);m.pop(T[1][0]+.5,.2,620);m.boom(T[2][0]+.4,.4)
    for k in range(12):m.pop(cut[1]+.15+k*.05,.08,360+k*30)
    for k,n in enumerate((72,76,79,84)):m.ding(T[4][0]+.35+k*.08,n)
    m.add(m.sweep(260,900,.4,3),T[5][0]+.12,.12);m.ding(T[5][0]+.5,88)
    d=T[8][1]-T[6][0];m.add(m.noise(d,200,1600,lambda u:np.sin(u*3.14)**.7),T[6][0],.16)
    for k in range(18):m.pop(T[9][0]+k*(T[9][1]-T[9][0])/18,.05,500+k*35)
    m.boom(T[9][1],.5);m.add(m.noise(T[12][1]-T[12][0]+.5,1500,9000,lambda u:np.sin(u*3.14)**.5),T[12][0]-.1,.08);m.ding(T[12][1],84);m.ding(T[12][1]+.09,88)
    for k,n in enumerate((79,84,88,91)):m.ding(T[14][0]+.1+k*.08,n)
    m.finish('n2.wav',T,OFF,'mn2.wav')
if __name__=='__main__':
    if sys.argv[1]=='s':sheet(frame,[.7,T[1][1]-.2,T[2][1]+.0,T[3][0]+1.2,T[4][1]-.2,T[5][1],T[6][1]+.1,T[7][1],T[8][1]-.1,T[9][0]+.6,T[10][1]-.3,T[11][1],T[12][1]-.05,T[13][0]+.8,END-.4],'n2.png')
    else:audio();film(frame,END,'mn2.wav','n2.mp4')
    print(END)

import json,math,os,subprocess,numpy as np,cv2,cairocffi as cairo,cairosvg,pycountry,soundfile as sf
from PIL import Image,ImageDraw,ImageFont
W,H,FPS=1080,1920,30
merc=lambda la:math.degrees(math.log(math.tan(math.pi/4+math.radians(max(-84,min(84,la)))/2)))
def load():
    T=json.load(open('countries-10m.json'));s,t=T['transform']['scale'],T['transform']['translate'];A=[]
    for a in T['arcs']:
        x=y=0;o=[]
        for p in a:x+=p[0];y+=p[1];o.append((x*s[0]+t[0],y*s[1]+t[1]))
        A.append(o)
    def ring(r):
        o=[]
        for i in r:
            a=A[i] if i>=0 else A[~i][::-1];o+=a[1:] if o else a
        return o
    G={};I={}
    for g in T['objects']['countries']['geometries']:
        n=g['properties']['name'];I[n]=g.get('id');n2={'Somaliland':'Somalia','N. Cyprus':'Cyprus'}.get(n,n)
        for p in ([g['arcs']] if g['type']=='Polygon' else g.get('arcs',[])):
            R=[ring(r) for r in p]
            if n!='Antarctica':
                for r in R:
                    o=0
                    for j in range(1,len(r)):
                        x=r[j][0]+o
                        if x-r[j-1][0]>180:o-=360;x-=360
                        elif x-r[j-1][0]<-180:o+=360;x+=360
                        r[j]=(x,r[j][1])
            xs=[q[0] for q in R[0]];ys=[q[1] for q in R[0]];m=n2
            if n=='Russia' and min(xs)>32 and max(xs)<37 and min(ys)>44 and max(ys)<46.5:m='Ukraine'
            R=[np.array([(x,merc(y)) for x,y in r]) for r in R];G.setdefault(m,[]).append(R)
    return G,I
G,I=load()
for n in G:G[n].sort(key=lambda R:-np.ptp(R[0][:,0])*np.ptp(R[0][:,1]))
FL={}
def flag(n):
    if n in FL:return FL[n]
    a={'Kosovo':'xk','Antarctica':None}.get(n,0)
    if a==0:
        c=pycountry.countries.get(numeric=str(I.get(n) or '').zfill(3));a=c.alpha_2.lower() if c else None
    p=f'fl/package/flags/4x3/{a}.svg';r=None
    if a and os.path.exists(p):
        o=f'fl/{a}.png'
        if not os.path.exists(o):cairosvg.svg2png(url=p,write_to=o,output_width=960,output_height=720)
        r=cairo.ImageSurface.create_from_png(o)
    FL[n]=r;return r
def path(c,Rs,f):
    for R in Rs:
        for r in R:
            p=f(r);c.move_to(*p[0])
            for q in p[1:]:c.line_to(*q)
            c.close_path()
class Scene:
    def __init__(s,lon,lat,span,rem=(),k=1.5,ext=None,style='flag',paint=None):
        s.w,s.h=int(W*k),int(H*k);s.z=s.w/(span*k);s.lon,s.my=lon,merc(lat);s.k=k;s.rem=list(rem)
        s.ext=ext or max(8,min(26,int(6+s.z*.22)));x0,x1=lon-span*k/2-3,lon+span*k/2+3;hh=s.h/s.z/2+3;y0,y1=s.my-hh,s.my+hh
        s.vis={}
        for n,P in G.items():
            for o in(-360,0,360):
                Q=[[r+[o,0] for r in R] for R in P if R[0][:,0].max()+o>x0 and R[0][:,0].min()+o<x1 and R[0][:,1].max()>y0 and R[0][:,1].min()<y1 and max(np.ptp(R[0][:,0]),np.ptp(R[0][:,1]))*s.z>(1.2 if n in s.rem else 3)]
                if Q:s.vis.setdefault(n,[]).extend(Q)
        f=lambda r:np.stack([(r[:,0]-lon)*s.z+s.w/2,(s.my-r[:,1])*s.z+s.h/2],1);s.f=f
        # ocean
        m=cairo.ImageSurface(cairo.FORMAT_A8,s.w,s.h);c=cairo.Context(m)
        for n,P in s.vis.items():path(c,P,f)
        c.set_fill_rule(cairo.FILL_RULE_WINDING);c.fill();L=np.frombuffer(m.get_data(),np.uint8).reshape(s.h,m.get_stride())[:,:s.w]
        sm=cv2.resize(L,(s.w//4,s.h//4),interpolation=cv2.INTER_AREA).astype(np.float32)/255
        g1=cv2.resize(cv2.GaussianBlur(sm,(0,0),5),(s.w,s.h));g2=cv2.resize(cv2.GaussianBlur(sm,(0,0),22),(s.w,s.h));gy=np.linspace(0,1,s.h)[:,None]
        a=np.zeros((s.h,s.w,4),np.uint8);C=lambda b,g,r:np.array([b,g,r],np.float32)
        q=(C(196,118,30)*(1-gy[...,None]*.25)+C(38,46,22)*np.clip(g2*1.5,0,1)[...,None]+C(20,52,48)*np.clip(g1*1.7,0,1)[...,None]);a[...,:3]=np.clip(q,0,255);a[...,3]=255
        s.base=a;c=s.ctx(a);keep={n:P for n,P in s.vis.items() if n not in s.rem}
        # soft shadow
        sh=cv2.GaussianBlur(np.roll(np.roll(sm,(s.ext+16)//4,0),3,1),(0,0),3.5);sh=cv2.resize(sh,(s.w,s.h))[...,None];a[...,:3]=(a[...,:3]*(1-.45*sh)).astype(np.uint8)
        # hole floor
        for n in s.rem:
            if n in s.vis:c.save();path(c,s.vis[n],f);c.set_source_rgb(.09,.05,.16);c.fill_preserve();c.set_source_rgb(.09,.05,.16);c.set_line_width(3);c.stroke();c.restore()
        s.draw(c,keep,paint)
        s.spr={}
        for n in s.rem:
            if n not in s.vis:continue
            A=np.concatenate([f(R[0]) for R in s.vis[n]]);x,y=np.floor(A.min(0)-8).astype(int);X,Y=np.ceil(A.max(0)+8+s.ext).astype(int)
            b=np.zeros((Y-y,X-x,4),np.uint8);c=s.ctx(b);c.translate(-x,-y);s.draw(c,{n:s.vis[n]},paint);s.spr[n]=(b,int(x),int(y))
        s.cv=None;s.alive=None
    def ctx(s,a):return cairo.Context(cairo.ImageSurface.create_for_data(memoryview(a).cast('B'),cairo.FORMAT_ARGB32,a.shape[1],a.shape[0],a.shape[1]*4))
    def draw(s,c,V,paint=None):
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        for d in range(s.ext,0,-2):
            u=d/s.ext;c.save();c.translate(0,d)
            for n,P in V.items():path(c,P,s.f)
            c.set_source_rgb(.16-.05*u,.20-.06*u,.34-.08*u);c.fill();c.restore()
        for n,P in V.items():
            c.save();path(c,P,s.f);fl=None if paint else flag(n)
            if paint:paint(c,n,s)
            elif fl:
                B=s.f(P[0][0]);x,y=B.min(0);w,h=B.max(0)-B.min(0);sc=max(w/960,h/720);p=cairo.SurfacePattern(fl);p.set_extend(cairo.EXTEND_PAD);p.set_filter(cairo.FILTER_BEST if sc<.5 else cairo.FILTER_BILINEAR)
                m=cairo.Matrix();m.scale(1/sc,1/sc);m.translate(-(x+w/2-480*sc),-(y+h/2-360*sc));p.set_matrix(m);c.set_source(p)
            else:c.set_source_rgb(.93,.95,.98)
            c.fill_preserve();c.clip_preserve()
            # inner shading
            c.set_source_rgba(1,1,1,.55);c.set_line_width(7);c.save();c.translate(0,3);c.stroke_preserve();c.restore();c.restore()
            path(c,P,s.f);c.set_source_rgb(1,1,1);c.set_line_width(max(2.2,min(5,s.z*.12)));c.stroke()
    def canvas(s,alive):
        a=frozenset(n for n in s.spr if n in alive)
        if a!=s.alive:
            s.cv=s.base.copy()
            for n in sorted(a,key=lambda n:s.spr[n][2]):blit(s.cv,s.spr[n][0],s.spr[n][1],s.spr[n][2])
            s.alive=a
        return s.cv
    def view(s,alive,cx,cy,zm,sh=(0,0),rot=0):  # cx,cy lon/lat; zm: 1 = full span
        k=zm;X,Y=s.pt(cx,cy);M=cv2.getRotationMatrix2D((X,Y),rot,k);M[0,2]+=W/2-X+sh[0];M[1,2]+=H/2-Y+sh[1];s.M=M;s.k_=k
        return cv2.warpAffine(s.canvas(alive),M,(W,H),flags=cv2.INTER_LINEAR if k>.72 else cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
    def pt(s,lon,lat):return (lon-s.lon)*s.z+s.w/2,(s.my-merc(lat))*s.z+s.h/2
    def xy(s,lon,lat):X,Y=s.pt(lon,lat);return tuple(s.M@np.array([X,Y,1]))
def blit(d,b,x,y,al=1):
    h,w=b.shape[:2];x0,y0=max(0,x),max(0,y);x1,y1=min(d.shape[1],x+w),min(d.shape[0],y+h)
    if x1<=x0 or y1<=y0:return
    s=b[y0-y:y1-y,x0-x:x1-x].astype(np.uint16);t=d[y0:y1,x0:x1];a=int(al*256);ia=255-(s[...,3:]*a>>8);t[...,:3]=np.minimum(255,(s[...,:3]*a>>8)+t[...,:3]*ia//255)
def blit_tf(d,b,cx,cy,sc,rot=0,al=1):
    h,w=b.shape[:2]
    if sc<=.02:return
    r=math.radians(rot);nw=int((abs(w*math.cos(r))+abs(h*math.sin(r)))*sc)+2;nh=int((abs(w*math.sin(r))+abs(h*math.cos(r)))*sc)+2
    M=cv2.getRotationMatrix2D((w/2,h/2),rot,sc);M[0,2]+=nw/2-w/2;M[1,2]+=nh/2-h/2;blit(d,cv2.warpAffine(b,M,(nw,nh),flags=cv2.INTER_LINEAR if sc>.6 else cv2.INTER_AREA),int(cx-nw/2),int(cy-nh/2),al)
def ctx(a):return cairo.Context(cairo.ImageSurface.create_for_data(memoryview(a).cast('B'),cairo.FORMAT_ARGB32,W,H,W*4))
K=(.07,.05,.13)
def ell(c,x,y,a,b):c.save();c.translate(x,y);c.scale(max(a,.1),max(b,.1));c.new_sub_path();c.arc(0,0,1,0,7);c.restore()
def face(c,x,y,s,mood,t,look=(0,0)):
    c.save();c.translate(x,y);c.scale(s,s);c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_line_join(cairo.LINE_JOIN_ROUND)
    blink=(t*.9)%1<.045 and mood not in('panic','cool');jx=math.sin(t*61)*1.6 if mood=='panic' else 0;c.translate(jx,0)
    e=1.18 if mood=='panic' else 1
    for sx in(-1,1):
        ell(c,sx*22,0,19*e,(3 if blink else 24*e));c.set_source_rgb(1,1,1);c.fill_preserve();c.set_source_rgb(*K);c.set_line_width(5);c.stroke()
        if not blink:
            p=6.5 if mood=='panic' else 10.5;ell(c,sx*22+look[0]*7-sx*2,look[1]*8+2,p,p*1.15);c.set_source_rgb(*K);c.fill();ell(c,sx*22+look[0]*7-sx*2+p*.35,look[1]*8+2-p*.4,p*.33,p*.33);c.set_source_rgb(1,1,1);c.fill()
        if mood in('worry','panic','sad'):c.move_to(sx*8,-38-(6 if mood=='panic' else 0));c.line_to(sx*38,-28-(4 if mood=='panic' else 0));c.set_source_rgb(*K);c.set_line_width(8);c.stroke()
        if mood=='smug':c.move_to(sx*6,-24);c.line_to(sx*40,-30);c.set_source_rgb(*K);c.set_line_width(8);c.stroke()
    c.set_source_rgb(*K);c.set_line_width(7)
    if mood=='panic':
        o=15+4*math.sin(t*30);ell(c,0,50,16,o);c.fill();ell(c,0,56+o*.3,9,o*.42);c.set_source_rgb(.95,.35,.42);c.fill()
        for i,sx in((0,-1),(1,1)):
            u=(t*2.2+i*.45)%1;ell(c,sx*(48+u*18),-18+u*u*50-u*22,5,8);c.set_source_rgba(.55,.86,1,1-u*.6);c.fill()
    elif mood in('worry','sad'):c.new_path();c.arc(0,52,13,3.6,5.85);c.stroke()
    else:c.new_path();c.arc(0,26,17,.45,2.7);c.stroke()
    if mood=='cool':
        for sx in(-1,1):
            c.new_path();c.move_to(sx*2,-17);c.line_to(sx*46,-17);c.curve_to(sx*46,16,sx*36,24,sx*22,22);c.curve_to(sx*8,20,sx*4,6,sx*2,-17);c.close_path();c.set_source_rgb(*K);c.fill();c.move_to(sx*22-10,-9);c.line_to(sx*22-2,-9);c.line_to(sx*22-14,10);c.set_source_rgba(1,1,1,.5);c.set_line_width(5);c.stroke()
        c.set_source_rgb(*K);c.set_line_width(8);c.move_to(-50,-17);c.line_to(50,-17);c.stroke()
    c.restore()
def poof(c,x,y,u,s=1,seed=0):
    if not 0<u<1:return
    r=np.random.default_rng(seed)
    P=[(x+math.cos(a)*d*s*(1-(1-u)**3),y+math.sin(a)*d*s*.75*(1-(1-u)**3)-40*u*s,q*s*(1-u**2)) for a,d,q in zip(r.uniform(0,6.28,11),r.uniform(30,125,11),r.uniform(24,46,11))]
    for a,b,q in P:ell(c,a,b,q+4,q+4)
    c.set_source_rgba(*K,.9);c.fill()
    for a,b,q in P:ell(c,a,b,q,q)
    c.set_source_rgb(1,1,1);c.fill()
    for a,b,q in P:ell(c,a+q*.2,b+q*.3,q*.55,q*.5)
    c.set_source_rgb(.86,.89,.96);c.fill()
FT={}
def font(p,s):
    if (p,s) not in FT:FT[p,s]=ImageFont.truetype(p,s)
    return FT[p,s]
TX={}
def label(s,size,fill=(255,255,255),st=None,f='mont.ttf',sc=(8,6,18)):
    k=(s,size,fill,st,f,sc)
    if k not in TX:
        st=st if st is not None else max(4,size//8);F=font(f,size);b=F.getbbox(s,stroke_width=st);w,h=b[2]-b[0]+16,b[3]-b[1]+28;im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
        d.text((8-b[0],16-b[1]),s,font=F,fill=sc,stroke_width=st,stroke_fill=sc);d.text((8-b[0],8-b[1]),s,font=F,fill=fill,stroke_width=st,stroke_fill=sc)
        a=np.asarray(im).astype(np.uint16);o=np.empty_like(a);o[...,3]=a[...,3];o[...,0]=a[...,2]*a[...,3]//255;o[...,1]=a[...,1]*a[...,3]//255;o[...,2]=a[...,0]*a[...,3]//255;TX[k]=o.astype(np.uint8)
    return TX[k]
def put(d,s,x,y,size,fill=(255,255,255),sc=1,rot=0,**k):b=label(s,size,fill,**k);(blit(d,b,int(x-b.shape[1]/2),int(y-b.shape[0]/2)) if abs(sc-1)<.01 and not rot else blit_tf(d,b,x,y,sc,rot))
YEL=(255,222,40);RED=(255,70,70)
def captions(d,T,PH,t,y=1290,size=84):
    for i,((a,b),s) in enumerate(zip(T,PH)):
        e=T[i+1][0] if i+1<len(T) else b+.5
        if not a<=t<min(e,b+.4):continue
        ws=s.split();cw=np.cumsum([0]+[len(w)+2 for w in ws]);cw=cw/cw[-1];j=min(len(ws)-1,int(np.searchsorted(cw,(t-a)/(b-a),'right')-1));gr=[];cur=[]
        for q,w in enumerate(ws):
            if cur and (len(cur)==3 or sum(len(ws[z])+1 for z in cur)+len(w)>19):gr.append(cur);cur=[]
            cur.append(q)
        gr.append(cur);g=next(g for g in gr if j in g);t0=a+(b-a)*cw[g[0]];pop=1+.18*max(0,1-(t-t0)/.1);L=[label(ws[q],size,YEL if q==j else (255,255,255)) for q in g];gap=2;tw=sum(l.shape[1]-16 for l in L)+gap*(len(L)-1)*8;f=min(1,960/tw)*pop;x=W/2-tw*f/2
        for q,l in zip(g,L):
            w=(l.shape[1]-16)*f;t1=a+(b-a)*cw[q];z=f*(1+.12*max(0,1-abs(t-t1-.05)/.09) if q==j else 1);blit_tf(d,l,x+w/2,y,z,0);x+=w+gap*8*f
ease=lambda f:(lambda f:f*f*(3-2*f))(min(1,max(0,f)))
out=lambda f:max(1e-3,1-(1-min(1,max(0,f)))**3)
class Mix:
    def __init__(s,END):s.sr=44100;s.END=END;s.A=np.zeros(int((END+3)*s.sr));s.r=np.random.default_rng(2)
    def add(s,x,t,g=1):i=max(0,int(t*s.sr));x=x[:max(0,len(s.A)-i)];s.A[i:i+len(x)]+=x*g
    def sweep(s,f0,f1,l,dec=6):n=np.arange(int(l*s.sr));f=f0*(f1/f0)**(n/len(n));return np.sin(6.283*np.cumsum(f)/s.sr)*np.exp(-n/s.sr*dec)
    def noise(s,l,lo,hi,env):
        n=int(l*s.sr);x=np.fft.rfft(s.r.normal(0,1,n));f=np.fft.rfftfreq(n,1/s.sr);x*=np.exp(-(np.log(np.maximum(f,1)/math.sqrt(lo*hi))/math.log(hi/lo))**2*2);x=np.fft.irfft(x,n);return x/abs(x).max()*env(np.linspace(0,1,n))
    def whoosh(s,t,g=.16,l=.38):s.add(s.noise(l,500,5000,lambda u:np.sin(u*3.14)**2),t-l/2,g)
    def pop(s,t,g=.3,f=420):s.add(s.sweep(f,f*2.4,.09,18),t,g)
    def boom(s,t,g=.6):s.add(s.sweep(130,36,.6,6),t,g);s.add(s.noise(.4,120,1800,lambda u:np.exp(-u*7)),t,g*.35)
    def ding(s,t,m=84,g=.14):
        for k,a in((1,1),(2.76,.4),(5.4,.15)):s.add(s.sweep(440*2**((m-69)/12)*k,440*2**((m-69)/12)*k,.9,6*k**.5),t,g*a)
    def pluck(s,m,t,g=.12,l=.4):
        f=440*2**((m-69)/12);n=np.arange(int(l*s.sr));x=sum(np.sin(6.283*f*k*n/s.sr)/k**1.3*np.exp(-n/s.sr*(7+4*k)) for k in range(1,7));s.add(x,t,g)
    def music(s,t0,t1,bpm=124,root=(57,57,53,55),g=1):
        b=60/bpm;k=0
        while t0+k*b/2<t1:
            t=t0+k*b/2;R=root[(k//8)%len(root)]
            if k%8 in(0,3,6):s.pluck(R-12,t,.2*g,.5)
            m=[12,None,19,None,15,19,None,24][k%8]
            if m:s.pluck(R+m,t,.075*g,.3)
            if k%4==0:s.add(s.sweep(140,45,.22,14),t,.34*g)
            if k%4==2:s.add(s.noise(.13,900,6000,lambda u:np.exp(-u*7)),t,.12*g)
            s.add(s.noise(.04,6000,14000,lambda u:np.exp(-u*6)),t+b/4,.035*g);k+=1
    def finish(s,voice,T,off,p):
        n=int(s.END*s.sr);g=np.ones(len(s.A))
        for a,b in T:g[int((a-.04)*s.sr):int((b+.06)*s.sr)]=.5
        s.A*=np.convolve(g,np.ones(2600)/2600,'same');v,_=sf.read(voice);s.add(v/abs(v).max(),off,.85);A=s.A[:n];k=int(.25*s.sr);A[-k:]*=np.linspace(1,0,k);sf.write(p,np.tanh(A),s.sr)
def film(frame,END,wav,o):
    p=subprocess.Popen(f'ffmpeg -y -v error -f rawvideo -pix_fmt bgra -s {W}x{H} -r {FPS} -i - -i {wav} -vf format=yuv420p -c:v libx264 -crf 18 -preset veryfast -af loudnorm=I=-14:TP=-1.5 -ar 44100 -c:a aac -b:a 192k -movflags +faststart -shortest tmp_{o}',shell=True,stdin=subprocess.PIPE)
    for n in range(int(END*FPS)):p.stdin.write(frame(n/FPS).tobytes())
    p.stdin.close();assert p.wait()==0;os.replace('tmp_'+o,o)
def sheet(frame,TT,o,c=5):
    Z=np.zeros((-(-len(TT)//c)*644,c*364,3),np.uint8)
    for i,t in enumerate(TT):Z[i//c*644:i//c*644+640,i%c*364:i%c*364+360]=cv2.resize(frame(t)[...,:3],(360,640),interpolation=cv2.INTER_AREA)
    cv2.imwrite(o,Z)

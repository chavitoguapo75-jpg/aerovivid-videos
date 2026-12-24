import sys
from carto import *
OFF=.12;T=[(a+OFF,b+OFF) for a,b in json.load(open('n4.json'))];END=T[-1][1]+1.2
PH=["YOU JUST QUIT SMOKING!","WATCH YOUR HEALTH BAR!","20 MINUTES","YOUR HEART RATE AND BLOOD PRESSURE DROP","12 HOURS","THE CARBON MONOXIDE IN YOUR BLOOD IS BACK TO NORMAL!","BUT THEN... THE BOSS FIGHT","THE FIRST FEW DAYS ARE THE HARDEST","CRAVINGS!","BAD SLEEP!","BAD MOOD!","HOLD ON!","FOR MOST PEOPLE IT FADES WITHIN WEEKS","3 MONTHS","BLOOD FLOW AND LUNGS IMPROVE!","1 YEAR","YOUR HEART DISEASE RISK IS CUT IN HALF!","10 YEARS!","SO IS YOUR RISK OF DYING FROM LUNG CANCER!","SO... WHAT DAY ARE YOU ON?"]
cut=[0,T[2][0]-.12,T[4][0]-.12,T[6][0]-.12,T[13][0]-.12,T[15][0]-.12,T[17][0]-.12,T[19][0]-.12,99]
hk=[(0,12),(T[3][0],12),(T[3][1],25),(T[5][0]+.4,25),(T[5][1],38),(T[8][0],38),(T[8][0]+.12,32),(T[9][0],32),(T[9][0]+.12,26),(T[10][0],26),(T[10][0]+.12,19),(T[12][0]+.2,19),(T[12][1],42),(T[14][0],42),(T[14][1],60),(T[16][0]+.3,60),(T[16][1],78),(T[18][0],78),(T[18][1],95),(END,95)]
hp=lambda t:float(np.interp(t,*zip(*hk)))
L=lambda a,b,f:tuple(x+(y-x)*f for x,y in zip(a,b))
def so(c,col,w=9,k=K):c.set_source_rgb(*col);c.fill_preserve();c.set_source_rgb(*k);c.set_line_width(w);c.stroke()
def rr(c,x,y,w,h,r):
    c.new_path();c.arc(x+w-r,y+r,r,-1.571,0);c.arc(x+w-r,y+h-r,r,0,1.571);c.arc(x+r,y+h-r,r,1.571,3.1416);c.arc(x+r,y+r,r,3.1416,4.712);c.close_path()
BGS=[((.20,.52,.95),(.10,.26,.66)),((.98,.40,.45),(.70,.14,.30)),((.80,.10,.18),(.48,.03,.10)),((.38,.18,.62),(.12,.05,.26)),((.22,.78,.78),(.07,.42,.56)),((1,.70,.26),(.92,.36,.20)),((.42,.76,1),(.16,.46,.92)),((.36,.82,.50),(.10,.52,.40))]
BG=[]
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
for a,b in BGS:
    f=np.clip(np.hypot(xx-W/2,(yy-820)*.8)/1150,0,1)[...,None];g=(np.array(a[::-1],np.float32)*(1-f)+np.array(b[::-1],np.float32)*f)*255;o=np.full((H,W,4),255,np.uint8);o[...,:3]=np.clip(g+np.random.default_rng(1).uniform(-1,1,(H,W,1)),0,255);BG.append(o)
def rays(c,t,al=.09,cx=W/2,cy=820):
    c.save();c.translate(cx,cy);c.rotate(t*.18);c.set_source_rgba(1,1,1,al)
    for i in range(12):
        a=i*math.pi/6;c.move_to(0,0);c.line_to(1700*math.cos(a),1700*math.sin(a));c.line_to(1700*math.cos(a+.26),1700*math.sin(a+.26));c.close_path()
    c.fill();c.restore()
BUMP=[(-95,-30,72),(-55,-92,70),(15,-112,72),(82,-78,70),(112,-12,70),(85,48,58),(20,62,62),(-55,52,64),(-105,22,56),(0,-20,110)]
def bit(c,x,y,s,mood,t,h=1,arms='idle',cape=0,look=(0,0),run=0):
    c.save();c.translate(x,y);c.scale(s,s);c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_line_join(cairo.LINE_JOIN_ROUND);b=1+.025*math.sin(t*6);col=L((.70,.62,.68),(1,.56,.70),h);dk=L((.52,.44,.52),(.90,.36,.55),h);lt=L((.80,.74,.79),(1,.75,.83),h)
    if cape:
        w=math.sin(t*13)*18;c.move_to(-70,20);c.curve_to(-190,40+w,-280,60-w,-360,140+w);c.line_to(-330,230-w);c.curve_to(-220,200+w,-120,190,-20,120);c.close_path();so(c,(.92,.15,.24),10)
    # legs
    for sx in(-1,1):
        k=math.sin(t*14+(sx>0)*3.14)*run;c.move_to(sx*40,95);c.line_to(sx*44+k*34,160-abs(k)*12);c.set_source_rgb(*K);c.set_line_width(22);c.stroke();ell(c,sx*56+k*34,168-abs(k)*12,34,20);so(c,(.95,.95,1),8)
    P={'idle':((-175,60+6*math.sin(t*5)),(175,60-6*math.sin(t*5))),'up':((-170,-130+10*math.sin(t*12)),(170,-130-10*math.sin(t*12))),'guard':((-100,130),(150,40)),'fly':((-150,80),(215,-70)),'point':((-170,70),(150,-170+8*math.sin(t*9))),'hold':((-100,-140+6*math.sin(t*30)),(100,-140-6*math.sin(t*30))),'wave':((-175,60),(180,-120+30*math.sin(t*11)))}[arms]
    for i,(ax,ay) in enumerate(P):
        sx=-1 if i==0 else 1;c.move_to(sx*120,30);c.curve_to(sx*165,45,ax*.95,ay+45 if ay<0 else ay-10,ax,ay);c.set_source_rgb(*K);c.set_line_width(20);c.stroke();ell(c,ax,ay,25,25);so(c,(1,1,1),8)
    c.scale(1/b,b)
    for bx,by,r in BUMP:ell(c,bx,by,r+10,r+10)
    c.set_source_rgb(*K);c.fill()
    for bx,by,r in BUMP:ell(c,bx,by,r,r)
    c.set_source_rgb(*dk);c.fill()
    for bx,by,r in BUMP:ell(c,bx-3,by-9,r-6,r-7)
    c.set_source_rgb(*col);c.fill()
    c.set_source_rgb(*dk);c.set_line_width(9)
    for a in(((-10,-170),(-30,-140),(10,-125),(-8,-98)),((-120,-85),(-90,-95),(-85,-60),(-55,-70)),((60,-140),(50,-110),(85,-105),(75,-78)),((120,-62),(110,-35),(145,-25),(130,0)),((-150,-10),(-125,-20),(-130,10),(-108,12)),((80,70),(95,50),(115,65),(128,45)),((-100,62),(-80,48),(-70,75),(-45,72))):c.move_to(*a[0]);c.curve_to(*a[1],*a[2],*a[3]);c.stroke()
    ell(c,-62,-108,26,14);c.set_source_rgba(1,1,1,.45);c.fill()
    face(c,4,-12,1.5,mood,t,look)
    c.restore()
def heart(c,x,y,s,col=(.95,.18,.30),mood='happy',t=0,grey=0):
    c.save();c.translate(x,y);c.scale(s,s);c.set_line_join(cairo.LINE_JOIN_ROUND)
    def P():c.new_path();c.move_to(0,170);c.curve_to(-90,95,-205,20,-200,-75);c.curve_to(-195,-175,-60,-200,0,-95);c.curve_to(60,-200,195,-175,200,-75);c.curve_to(205,20,90,95,0,170);c.close_path()
    P();so(c,tuple(v*.75 for v in col),20);c.save();P();c.clip();c.translate(-6,-16);P();c.set_source_rgb(*col);c.fill();ell(c,-105,-105,42,26);c.set_source_rgba(1,1,1,.55);c.fill();c.restore();face(c,0,-25,1.55,mood,t);c.restore()
def cig(c,x,y,s,r):
    c.save();c.translate(x,y);c.rotate(r);c.scale(s,s);rr(c,-90,-17,130,34,8);so(c,(1,1,1),8);rr(c,40,-17,60,34,8);so(c,(.96,.62,.28),8);rr(c,-104,-16,20,32,6);so(c,(.4,.4,.45),8);c.restore()
def monster(c,x,y,s,t,ang=1):
    c.save();c.translate(x,y);c.scale(s,s);c.set_line_join(cairo.LINE_JOIN_ROUND);c.set_line_cap(cairo.LINE_CAP_ROUND)
    N=16;PT=[]
    for i in range(N):
        a=i/N*6.283;r=235+(34 if i%2 else -14)+14*math.sin(t*5+i*1.7);PT.append((math.cos(a)*r*1.08,math.sin(a)*r+(26 if math.sin(a)>.5 else 0)))
    def P(k=1):
        c.new_path();M=[((PT[i][0]+PT[i-1][0])/2*k,(PT[i][1]+PT[i-1][1])/2*k) for i in range(N)];c.move_to(*M[0])
        for i in range(N):
            p=PT[i][0]*k,PT[i][1]*k;q=M[(i+1)%N];m=M[i];c.curve_to(m[0]+(p[0]-m[0])*.66,m[1]+(p[1]-m[1])*.66,q[0]+(p[0]-q[0])*.66,q[1]+(p[1]-q[1])*.66,*q)
        c.close_path()
    for sx in(-1,1):
        c.move_to(sx*215,40);c.curve_to(sx*330,20,sx*330,-70,sx*(300+12*math.sin(t*9)),-150);c.set_source_rgb(*K);c.set_line_width(78);c.stroke_preserve();c.set_source_rgb(.43,.36,.58);c.set_line_width(56);c.stroke()
        for q in(-1,0,1):c.move_to(sx*300+q*24-9,-165);c.line_to(sx*300+q*28,-218);c.line_to(sx*300+q*24+9,-165);so(c,(1,1,1),6)
    P();so(c,(.36,.29,.50),20);c.save();P();c.clip();c.translate(-10,-18);P(.95);c.set_source_rgb(.50,.42,.66);c.fill();c.restore()
    for sx in(-1,1):
        ell(c,sx*88,-50,60,64);so(c,(1,.93,.35),11);ell(c,sx*80,-40,20,26);c.set_source_rgb(*K);c.fill();c.move_to(sx*18,-88);c.line_to(sx*165,-150);c.set_source_rgb(*K);c.set_line_width(30);c.stroke()
    o=38+16*abs(math.sin(t*7));c.move_to(-135,55);c.curve_to(-60,85,60,85,135,55);c.curve_to(120,95+o*1.6,-120,95+o*1.6,-135,55);c.close_path();so(c,(.32,.03,.12),11)
    for q in range(-3,4):c.move_to(q*34-14,66+(9-q*q)*1.3);c.line_to(q*34+14,66+(9-q*q)*1.3);c.line_to(q*34,92+(9-q*q)*1.6);c.close_path();c.set_source_rgb(1,1,1);c.fill()
    c.restore()
def co(c,x,y,s,t,r=0,mood='worry'):
    c.save();c.translate(x,y);c.rotate(r);c.scale(s,s);ell(c,62,24,60,60);so(c,(.42,.44,.52),11);ell(c,-28,0,86,86);so(c,(.58,.60,.68),11);ell(c,-58,-40,20,12);c.set_source_rgba(1,1,1,.5);c.fill();face(c,-26,-8,1.12,mood,t);c.restore()
def rbc(c,x,y,s,r):
    c.save();c.translate(x,y);c.rotate(r);ell(c,0,0,78*s,52*s);so(c,(.96,.26,.30),8,(.42,.02,.08));ell(c,0,2,42*s,24*s);c.set_source_rgb(.80,.12,.18);c.fill();c.restore()
def lungs(c,x,y,s,h,t):
    c.save();c.translate(x,y);c.scale(s,s);c.set_line_join(cairo.LINE_JOIN_ROUND);c.set_line_cap(cairo.LINE_CAP_ROUND);col=L((.50,.44,.50),(1,.55,.66),h);dk=L((.36,.31,.37),(.88,.36,.50),h);br=1+.05*math.sin(t*3.6)
    c.move_to(0,-330);c.line_to(0,-160);c.set_source_rgb(*K);c.set_line_width(76);c.stroke_preserve();c.set_source_rgb(.95,.88,.90);c.set_line_width(52);c.stroke()
    for k in range(4):c.move_to(-24,-310+k*38);c.line_to(24,-310+k*38);c.set_source_rgb(.78,.66,.72);c.set_line_width(9);c.stroke()
    for sx in(-1,1):
        c.move_to(0,-165);c.line_to(sx*95,-90);c.set_source_rgb(*K);c.set_line_width(56);c.stroke_preserve();c.set_source_rgb(.95,.88,.90);c.set_line_width(34);c.stroke()
        c.save();c.scale(br,br)
        def P():c.new_path();c.move_to(sx*45,-120);c.curve_to(sx*70,-260,sx*170,-250,sx*230,-110);c.curve_to(sx*300,40,sx*310,190,sx*270,235);c.curve_to(sx*210,280,sx*70,235,sx*48,160);c.close_path()
        P();so(c,dk,18);c.save();P();c.clip();c.translate(-7,-16);P();c.set_source_rgb(*col);c.fill();c.restore()
        r=np.random.default_rng(4)
        if h<.95:
            for _ in range(9):ell(c,sx*r.uniform(85,235),r.uniform(-120,190),r.uniform(9,24)*(1-h),r.uniform(8,20)*(1-h));c.set_source_rgba(.16,.13,.18,.75);c.fill()
        ell(c,sx*145,-165,30,17);c.set_source_rgba(1,1,1,.4);c.fill();face(c,sx*165,20,1.25,'sad' if h<.35 else 'happy',t+sx*.2);c.restore()
    c.restore()
def hud(f,c,t):
    h=hp(t);hit=any(0<=t-T[k][0]<.22 for k in(8,9,10));x=math.sin(t*70)*10 if hit else 0;c.save();c.translate(x,0)
    rr(c,150,222,800,84,42);c.set_source_rgb(*K);c.fill();rr(c,162,234,776,60,30);c.set_source_rgb(.26,.22,.36);c.fill()
    w=max(60,776*h/100);col=(.95,.24,.28) if h<28 else (1,.72,.16) if h<55 else (.30,.86,.40);rr(c,162,234,w,60,30);c.set_source_rgb(*((1,1,1) if hit and int(t*30)%2 else col));c.fill();rr(c,182,243,max(20,w-40),14,7);c.set_source_rgba(1,1,1,.45);c.fill()
    c.save();c.translate(150,264);c.scale(.36,.36);c.move_to(0,170);c.curve_to(-90,95,-205,20,-200,-75);c.curve_to(-195,-175,-60,-200,0,-95);c.curve_to(60,-200,195,-175,200,-75);c.curve_to(205,20,90,95,0,170);c.close_path();so(c,(.95,.2,.3),30);c.restore();c.restore()
    put(f,f"{int(round(h))}%",835+x,262,50)
R0=np.random.default_rng(8);RB=[(R0.uniform(0,W+400),R0.uniform(560,1160),R0.uniform(.8,1.4),R0.uniform(0,6),R0.uniform(260,520)) for _ in range(20)]
def frame(t):
    i=next(k for k in range(8) if cut[k]<=t<cut[k+1]);u=t-cut[i];f=BG[i].copy();c=ctx(f);sh=0
    for k,g in((8,30),(9,30),(10,34),(6,24)):
        a=t-T[k][0]-(.45 if k==6 else 0)
        if 0<=a<.35:sh=max(sh,g*(1-a/.35)**2)
    z=1+.045*min(1,u/3);c.translate(W/2,820);c.scale(z,z);c.translate(-W/2+math.sin(t*63)*sh,-820+math.cos(t*51)*sh);rays(c,t,.05 if i in(2,3) else .10)
    en=out(u/.22);big=None
    if i==0:
        ell(c,W/2,1110,360,46);c.set_source_rgba(0,0,0,.22);c.fill()
        rr(c,745,900,190,210,26);so(c,(.62,.68,.80),13);rr(c,725,868,230,46,20);so(c,(.76,.82,.92),13)
        for k in(0,1,2):c.move_to(795+k*46,945);c.line_to(795+k*46,1075);c.set_source_rgb(.44,.50,.62);c.set_line_width(12);c.stroke()
        a=min(1,max(0,(t-.15)/.55))
        if a<1:cig(c,520+320*a,760-420*a*(1-a)*2+110*a,1.05,a*9)
        elif t<1.1:poof(c,840,850,(t-.7)/.4,.7,3)
        bit(c,430,930,1.5,'happy' if t>.95 else 'worry',t,.12,'up' if t>.95 and t<T[1][0] else 'point' if t>=T[1][0] else 'idle',look=(.5,-.6) if t<.8 else (0,-1) if t>T[1][0] else (0,0))
        if t>T[1][0]:
            q=math.sin(t*12)*14;c.move_to(300,420+q);c.line_to(235,500+q);c.line_to(278,500+q);c.line_to(278,590+q);c.line_to(322,590+q);c.line_to(322,500+q);c.line_to(365,500+q);c.close_path();so(c,(1,.87,.16),13)
    if i==1:
        big="20 MIN";fr=np.interp(t,[T[3][0],T[3][1]],[4.2,1.9]);ph=(t*fr)%1;be=math.exp(-ph*5);heart(c,W/2,800,1.55*en*(1+.13*be),mood='panic' if t<T[3][0]+.5 else 'happy',t=t)
        rr(c,130,1040,820,150,30);so(c,(.06,.10,.14),12);c.save();rr(c,136,1046,808,138,26);c.clip();c.new_path();pe=np.interp(t,[T[3][0],T[3][1]],[120,270])
        for x in range(130,960,4):
            v=((x-130)-t*330)%pe;y=1115+(0 if v>50 else -50*math.sin(v/50*6.283) if v<50 else 0)
            c.line_to(x,y)
        c.set_source_rgb(.3,1,.5);c.set_line_width(9);c.stroke();c.restore()
    if i==2:
        big="12 HOURS";c.rectangle(-60,470,W+120,770);c.set_source_rgb(.62,.05,.12);c.fill()
        for y in(470,1240):
            c.move_to(-60,y)
            for x in range(-60,W+80,20):c.line_to(x,y+14*math.sin(x*.014+t*5))
            c.set_source_rgb(1,.52,.52);c.set_line_width(52);c.stroke()
        for x,y,s,r,v in RB:X=(x-t*v)%(W+400)-200;rbc(c,X,y+math.sin(t*3+r)*12,s,math.sin(t*2+r)*.4)
        o=t-T[5][0]-.55
        for k,(x,y) in enumerate(((230,640),(560,600),(850,690),(330,930),(660,900),(880,1020))):
            a=max(0,o-k*.16);X=x+math.sin(t*3+k)*16;Y=y+math.cos(t*2.6+k)*14
            if a<.62:
                if a>0:X+=math.copysign(1,x-540)*a*a*2600;Y-=a*1100-a*a*900
                co(c,X,Y,.92*en,t+k*.3,a*11*(1 if k%2 else -1),'panic' if o>-.1 else 'smug')
            if 0<a<.45:poof(c,x,y,a/.45,.8,k)
        if o>1.0:bit(c,540,860,1.25*out((o-1)/.2),'happy',t,.38,'up')
    if i==3:
        A=T[11][0];fd=ease((t-T[12][0]-.1)/(T[12][1]-T[12][0]));mz=(1.12-.86*fd)*out((u-.25)/.3)
        ell(c,W/2,1190,430,50);c.set_source_rgba(0,0,0,.3);c.fill()
        if mz>.03:monster(c,620+190*fd+math.sin(t*3)*14,740+330*fd,mz,t)
        pun=[t-T[k][0] for k in(8,9,10)];hit=any(0<=a<.3 for a in pun)
        bit(c,250-(40 if hit else 0),1060,.92,'panic' if t<A else 'happy' if t>T[12][0]+.5 else 'worry',t,hp(t)/60,'guard' if t<T[12][0]+.4 else 'up',look=(.8,-.7))
        for a in pun:
            if 0<=a<.3:
                c.save();c.translate(330,960);c.rotate(a*4);N=11
                for q in range(N*2):r=(150 if q%2==0 else 70)*(1-a/.4)*1.15;c.line_to(math.cos(q*3.1416/N)*r,math.sin(q*3.1416/N)*r)
                c.close_path();so(c,(1,.86,.2),12);c.restore()
        if t>A-.05 and fd<.95:
            g=out((t-A)/.15);c.save();c.translate(395,1020);c.scale(g,g);c.move_to(0,-130);c.curve_to(50,-95,85,-95,100,-95);c.curve_to(105,20,70,100,0,140);c.curve_to(-70,100,-105,20,-100,-95);c.curve_to(-85,-95,-50,-95,0,-130);c.close_path();so(c,(.30,.66,1),14);c.move_to(-38,0);c.line_to(-8,34);c.line_to(46,-36);c.set_source_rgb(1,1,1);c.set_line_width(24);c.set_line_cap(cairo.LINE_CAP_ROUND);c.stroke();c.restore()
        if t<T[7][0]-.02 and u>.3:big="BOSS FIGHT!"
        elif t<T[8][0]:big="DAYS 1-3"
        elif t>=T[12][0]:big="WEEK 4"
    if i==4:
        big="3 MONTHS";h=ease((t-T[14][0])/(T[14][1]-T[14][0]));lungs(c,W/2,900,1.18*en,h,t)
        for k in range(14):
            v=(t*.55+k*.137)%1;x=130+(k*211)%820;y=1230-v*760;ell(c,x+math.sin(t*3+k)*20,y,15*h+.1,15*h+.1);c.set_source_rgba(1,1,1,.8*h*(1-v));c.fill()
    if i==5:
        big="1 YEAR";g=ease((t-T[16][0]-.35)/.75);heart(c,W/2,690,1.08*en,mood='worry' if g<.4 else 'cool',t=t)
        cx,cy=W/2,1165;c.set_line_cap(cairo.LINE_CAP_BUTT);c.new_path();c.arc(cx,cy,235,3.1416,6.2832);c.set_source_rgb(*K);c.set_line_width(112);c.stroke()
        for q,cl in enumerate(((.30,.86,.40),(.72,.88,.26),(1,.76,.18),(1,.46,.2),(.95,.2,.24))):c.new_path();c.arc(cx,cy,235,3.1416+q*.6283,3.1416+(q+1)*.6283);c.set_source_rgb(*cl);c.set_line_width(86);c.stroke()
        an=3.1416*(1+np.interp(g,[0,1],[.92,.46]))+math.sin(t*22)*.02;c.move_to(cx,cy);c.line_to(cx+math.cos(an)*245,cy+math.sin(an)*245);c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_source_rgb(*K);c.set_line_width(28);c.stroke();ell(c,cx,cy,34,34);so(c,(1,1,1),12)
    if i==6:
        big="10 YEARS"
        for k in range(7):
            s=.7+.5*((k*37)%10)/10;x=W+300-((t*(420+k*70)+k*330)%(W+700));y=520+(k*173)%700
            for a,b,q in((-70,10,50),(0,-22,72),(75,8,54),(0,24,60)):ell(c,x+a*s,y+b*s,q*s,q*s*.8)
            c.set_source_rgba(1,1,1,.92);c.fill()
        c.save();c.translate(560,800+math.sin(t*4)*26);c.rotate(-.16+.04*math.sin(t*3));bit(c,0,0,1.5*en,'smug' if t<T[18][0] else 'happy',t,1,'fly',cape=1,look=(.5,-.3));c.restore()
    if i==7:
        ell(c,W/2,1130,350,46);c.set_source_rgba(0,0,0,.2);c.fill();bit(c,W/2,960-abs(math.sin(t*7))*46,1.75*en,'happy',t,1,'wave' if t<T[19][0]+.8 else 'point')
        for k in range(26):
            v=(t*.5+k*.0385*3)%1;c.save();c.translate((k*173)%W,380+v*1050);c.rotate(t*4+k);c.rectangle(-14,-8,28,16);c.set_source_rgb(*((1,.86,.2),(1,.35,.45),(.35,.75,1),(1,1,1))[k%4]);c.fill();c.restore()
    c=None;c=ctx(f);hud(f,c,t);c=None
    if big:put(f,big,W/2,425,128 if len(big)<10 else 112,YEL,.7+.3*out(u/.14) if big not in("DAYS 1-3","WEEK 4") else 1,0)
    if i==5 and t>T[16][0]+1.05:put(f,"-50%",815,690,140,(90,240,120),1.5-.5*out((t-T[16][0]-1.05)/.14),-5)
    if i==6 and t>T[18][0]+.9:put(f,"-50%",W/2,1090,170,(90,240,120),1.5-.5*out((t-T[18][0]-.9)/.14),-5)
    if i==7:put(f,"DAY ?",W/2,500,190,YEL,1+.05*math.sin(t*9),-4)
    captions(f,T,PH,t,1330)
    a=min(abs(t-x) for x in cut[1:-1])
    if a<.07:f[...,:3]=cv2.addWeighted(f[...,:3],.45+.55*a/.07,np.full_like(f[...,:3],255),.55*(1-a/.07),0)
    return f
def audio():
    m=Mix(END);m.music(0,T[6][0]-.15,122,(60,60,57,53));m.music(T[6][0]+.4,T[11][0]-.1,132,(45,45,46,44),1.1);m.music(T[11][0]+.1,END-.5,126,(60,55,57,53),1.05)
    for x in cut[1:-1]:m.whoosh(x)
    m.pop(.18,.2);m.boom(.7,.3);m.pop(.95,.2,500);m.ding(T[1][0]+.1,81)
    x=T[3][0]-.8
    while x<T[3][1]:
        for q in(0,.13):m.add(m.sweep(95,48,.16,16),x+q,.32)
        x+=1/np.interp(x,[T[3][0],T[3][1]],[4.2,1.9])*1.0
    for k in range(6):m.pop(T[5][0]+.55+k*.16,.2,340+k*50);m.whoosh(T[5][0]+.62+k*.16,.07,.2)
    m.boom(T[6][0]+.45,.8);m.add(m.noise(.9,60,500,lambda u:np.sin(u*3.14)),T[6][0]+.35,.3)
    for k in(8,9,10):m.boom(T[k][0],.6);m.add(m.noise(.16,700,6000,lambda u:np.exp(-u*7)),T[k][0],.25)
    m.ding(T[11][0],79);m.add(m.sweep(700,120,1.3,1.6),T[12][0]+.1,.09)
    for w,ns in((T[14][0]+.3,(72,76,79)),(T[16][0]+1.05,(76,79,84)),(T[18][0]+.9,(79,84,88)),(T[19][0],(84,88,91,96))):
        for k,n in enumerate(ns):m.ding(w+k*.07,n)
    m.finish('n4.wav',T,OFF,'mn4.wav')
if __name__=='__main__':
    if sys.argv[1]=='s':sheet(frame,[.45,T[1][0]+.4,T[3][0]+.6,T[5][0]+.3,T[5][0]+1.1,T[5][1]+.1,T[6][0]+1,T[9][0]+.08,T[11][0]+.3,T[12][1]-.1,T[14][0]+.1,T[14][1],T[16][1],T[18][1]-.1,END-.5],'n4.png')
    else:audio();film(frame,END,'mn4.wav','n4.mp4')
    print(END)

import sys
from carto import *
OFF=.12;T=[(a+OFF,b+OFF) for a,b in json.load(open('n1.json'))];END=T[-1][1]+1.15
PH=["WHAT IF EVERY COUNTRY WITHOUT A COAST","JUST VANISHED?!","SWITZERLAND?","GONE!","AUSTRIA?","GONE!","EUROPE LOSES 14 COUNTRIES!","AFRICA? SIXTEEN!","AND LESOTHO LEAVES A HOLE RIGHT INSIDE SOUTH AFRICA!","KAZAKHSTAN IS THE BIGGEST ONE","AND IT LEAVES A GIANT CRATER IN ASIA!","NORTH AMERICA?","ZERO! NOT EVEN A SCRATCH!","BUT WAIT... BOLIVIA!","IT LOST ITS COAST IN A WAR WITH CHILE","BUT IT STILL HAS A NAVY!","43 COUNTRIES GONE.","AND THE NAVY WITHOUT AN OCEAN","GOES LAST!"]
AF="Botswana|Burkina Faso|Burundi|Central African Rep.|Chad|eSwatini|Ethiopia|Malawi|Mali|Niger|Rwanda|S. Sudan|Uganda|Zambia|Zimbabwe".split('|')
EU="Belarus|Czechia|Hungary|Slovakia|Serbia|Moldova|Macedonia|Luxembourg|Liechtenstein|Andorra|San Marino|Vatican".split('|')
AS="Mongolia|Uzbekistan|Turkmenistan|Afghanistan|Kyrgyzstan|Tajikistan|Nepal|Laos|Bhutan|Azerbaijan|Armenia".split('|')
ALL=AF+EU+AS+['Switzerland','Austria','Lesotho','Kazakhstan','Bolivia','Paraguay'];assert len(ALL)==44 and all(n in G for n in ALL)
kill={'Switzerland':T[3][0]+.02,'Austria':T[5][0]+.02,'Lesotho':T[8][0]+.55,'Kazakhstan':T[10][0]+.75,'Paraguay':T[13][0]+.25,'Bolivia':T[18][0]+.12}
for j,n in enumerate(EU):kill[n]=T[6][0]+.2+j*.09
for j,n in enumerate(AF):kill[n]=T[7][0]+.35+j*.055
for j,n in enumerate(AS):kill[n]=T[10][0]+1.05+j*.06
POOF=T[1][0]+.12
S=[Scene(22,17,128,ALL,1.25),Scene(13,48.3,34,ALL,1.5),Scene(19,3,84,ALL,1.25),Scene(25.5,-28.5,28,ALL,1.4),Scene(74,41,88,ALL,1.3),Scene(-98,46,92,ALL,1.3),Scene(-66,-19,36,ALL,2),Scene(-61,-20,76,ALL,2)]
cut=[0,T[2][0]-.12,T[7][0]-.12,T[8][0]+.02,T[9][0]-.12,T[11][0]-.12,T[13][0]-.1,T[16][0]-.08,99]
A=lambda a,b,t,f=ease:f((t-a)/(b-a))
def cam(i,t):
    m=lambda a,b,f:a+(b-a)*f
    if i==0:f=t/cut[1];return 21,16+f*3,1+.12*f
    if i==1:
        a=A(cut[1],cut[1]+.3,t,out);b=A(T[4][0]-.12,T[4][0]+.12,t);c=A(T[6][0]-.08,T[6][0]+.25,t);x,y,z=m(13,8.4,a),m(48,46.6,a),m(1,2.1,a);x,y,z=m(x,14,b),m(y,47.4,b),z+.05*b;return m(x,16,c),m(y,48.4,c),m(z,1.02,c)+.06*A(T[6][0],cut[2],t)
    if i==2:return 19,3,1+.1*(t-cut[2])
    if i==3:return 26.5,-28.8,1+.16*A(cut[3],cut[4],t)
    if i==4:c=A(kill['Kazakhstan']+.1,kill['Kazakhstan']+.4,t);return m(67,74,c),m(47,41,c),m(1.5,1.02,c)
    if i==5:return -98,46,1+.05*(t-cut[5])
    if i==6:c=A(T[15][0]-.05,T[15][0]+.35,t);return m(-66,-68.2,c),m(-19,-16.3,c),m(1,2.0,c)
    c=A(T[17][0]-.05,T[17][0]+.5,t);return m(-61,-65,c),m(-20,-17,c),m(1.0,2.0,c)+.05*A(T[17][0],END,t)
C0={}
def cen(sc,n):
    b,x,y=sc.spr[n];return x+b.shape[1]/2,y+(b.shape[0]-sc.ext)/2
def boat(c,x,y,s,t):
    c.save();c.translate(x,y+math.sin(t*4)*5);c.rotate(math.sin(t*3)*.05);c.scale(s,s);c.set_line_join(cairo.LINE_JOIN_ROUND)
    def sh(P,col):
        c.move_to(*P[0]);[c.line_to(*p) for p in P[1:]];c.close_path();c.set_source_rgb(*col);c.fill_preserve();c.set_source_rgb(*K);c.set_line_width(6);c.stroke()
    c.set_source_rgb(*K);c.set_line_width(6);c.move_to(20,-60);c.line_to(20,-118);c.stroke()
    w=math.sin(t*8)*4
    for k,q in enumerate(((.84,.17,.12),(.98,.89,.0),(.0,.48,.2))):
        c.rectangle(22,-118+k*11+w*.3,50,11);c.set_source_rgb(*q);c.fill()
    c.rectangle(22,-118+w*.3,50,33);c.set_source_rgb(*K);c.set_line_width(4);c.stroke()
    sh([(-34,-24),(-34,-60),(44,-60),(54,-24)],(.97,.97,1));sh([(-14,-60),(-14,-86),(12,-86),(12,-60)],(1,.36,.3))
    for q in(-14,12,36):ell(c,q,-42,7,7);c.set_source_rgb(.4,.75,1);c.fill_preserve();c.set_source_rgb(*K);c.set_line_width(4);c.stroke()
    sh([(-92,-24),(96,-24),(70,22),(-68,22)],(.36,.42,.56));sh([(-80,2),(82,2),(70,22),(-68,22)],(.9,.26,.26));c.restore()
def frame(t):
    i=next(k for k in range(8) if cut[k]<=t<cut[k+1]);sc=S[i];sh=0
    for n,tk in kill.items():
        a=t-tk-.14
        if 0<=a<.35 and i:sh=max(sh,(46 if n=='Kazakhstan' else 26 if n in('Switzerland','Austria','Bolivia','Lesotho') else 9)*(1-a/.35)**2)
    if i==0 and 0<t-POOF<.4:sh=34*(1-(t-POOF)/.4)**2
    n_=t*FPS;alive={n for n in sc.spr if t<(POOF if i==0 else kill[n])}
    if i==7:alive&={'Bolivia'}
    f=sc.view(alive,*cam(i,t),(math.sin(n_*2.1)*sh,math.cos(n_*1.7)*sh),0)
    # flying-off sprites
    fx=[]
    for n in sc.spr:
        a=t-(POOF if i==0 else kill[n])
        if 0<=a<.75:
            X,Y=cen(sc,n);x,y=sc.M@np.array([X,Y,1]);u=min(1,a/.14);k=sc.k_;big=min(1.6,max(.35,max(sc.spr[n][0].shape[:2])*k/330));fx.append((n,a,x,y,big))
            if a<.14:blit_tf(f,sc.spr[n][0],x,y-55*out(u)*big,k*(1+.14*u),math.sin(a*60)*3)
            else:
                v=(a-.14)/.34
                if v<1:blit_tf(f,sc.spr[n][0],x,y-55*big+v*v*75*big,k*1.14*(1-v**1.6),v*150*(1 if len(n)%2 else -1))
    c=ctx(f)
    for n,a,x,y,b in fx:
        if a>.2 and (i or b>.36):poof(c,x,y,(a-.2)/.5,b*(.75 if i else .6),len(n)*7)
    F=lambda n,lon,lat,s,mood,look=(0,0),j=0:(lambda p:face(c,p[0],p[1]-abs(math.sin(t*7+j))*8*s,s*sc.k_*1.28,mood,t+j*.37,look))(sc.xy(lon,lat))
    if i==0 and t<POOF:
        for j,(lo,la,s) in enumerate(((67,48,.62),(103,46.5,.55),(18.5,15,.42),(-3.5,17,.42),(39.5,8.5,.42))):F('',lo,la,s,'happy' if t<T[0][0]+.9 else 'worry',(0,0),j)
    if i==0 and t>POOF+.2:
        for j,(lo,la,s) in enumerate(((3,28,.5),(104,34,.62),(79,22,.5),(95,62,.7),(23,-3,.42))):F('',lo,la,s,'panic',(0,0),j)
    if i==1:
        if t<kill['Switzerland']:F('',8.25,46.85,.62,'panic' if t>T[2][0]+.2 else 'worry')
        if t<kill['Austria']:F('',14.6,47.55,.6,'panic' if t>T[4][0]+.18 else 'worry',(-1,0) if t<T[4][0] else (0,0),1)
        if t>kill['Switzerland']+.1:
            for j,(lo,la,l) in enumerate(((10.3,51.3,.8),(2.6,46.9,.75),(19.3,52.3,.75),(25,45.9,.65),(12.6,42.9,.42))):F('',lo,la,l*(.62 if t<T[6][0] else 1),'panic' if t>T[6][0]+.3 else 'worry',(.6,.3),j)
    if i==2:
        for j,(lo,la,s) in enumerate(((2.5,28,.7),(30,26.5,.55),(23.5,-2.5,.62),(8,9.7,.5),(17.5,-12,.5),(23,-31,.55))):F('',lo,la,s,'panic' if t>T[7][0]+.4 else 'worry',(0,0),j)
    if i==3:
        F('',22.4,-31,1.5,'panic' if t>kill['Lesotho'] else 'happy',(.8,-.2))
        if t<kill['Lesotho']:F('',28.25,-29.3,.52,'worry' if t<kill['Lesotho']-.3 else 'panic',(0,0),1)
    if i==4:
        if t<kill['Kazakhstan']:F('',67.5,48,1.15,'happy' if t<T[10][0]-.1 else 'panic')
        if t>kill['Kazakhstan']+.15:
            for j,(lo,la,s) in enumerate(((103,34,1.0),(79,22,.8),(35,39.2,.6),(88,60,1.1))):F('',lo,la,s,'panic',(-.6,-.2) if lo>60 else (.7,-.5),j)
    if i==5:
        z=t>T[12][0]
        for j,(lo,la,s) in enumerate(((-99,39.5,1.25),(-106,57.5,1.35),(-102.5,24,.6),(-42,71,.8))):F('',lo,la,s,'cool' if t>T[12][0]+j*.09 else 'happy',(0,0),j)
    if i==6:
        if t<T[15][0]+.1:F('',-64.4,-17,1.25,'happy' if t<T[14][0] else 'sad',(-.9,.6) if t>T[14][0] else (0,0))
        if T[14][0]<t<T[15][0]:F('',-70.6,-29,.55,'smug',(0,-1),2);x,y=sc.xy(-70,-22.4);c.save();c.translate(x,y);r=1+.08*math.sin(t*14);c.scale(r,r);c.set_dash([22,14],t*40);c.set_source_rgb(1,.2,.2);c.set_line_width(12);ell(c,0,0,62,150);c.stroke();c.restore()
    if i in(6,7) and t>T[15][0]-.1:
        p=sc.xy(-69.35,-15.85);a=min(1,max(.03,(t-T[15][0]+.05)/.18));q=t-kill['Bolivia']
        if q<.14:
            s=sc.k_*(.62 if i==6 else .5)*(1+.25*math.sin(a*3.14))*a;ell(c,p[0],p[1]+14*s,135*s,38*s);c.set_source_rgb(.15,.55,.9);c.fill_preserve();c.set_source_rgb(1,1,1);c.set_line_width(5);c.stroke();boat(c,p[0],p[1],s*1.05,t)
        elif q<1.0:
            v=(q-.14)/.86;c.save();c.translate(p[0]+v*140,p[1]-900*v*(1-v)*1.1+v*v*380);c.rotate(v*7);boat(c,0,0,sc.k_*.5*(1-v*.3),t);c.restore()
    if i==7 and t<kill['Bolivia']:F('',-64.0,-17.3,.62 if t<T[17][0] else .7,'worry' if t<T[18][0]-.15 else 'panic',(-.7,0))
    del c
    # flash
    if i==0 and 0<=t-POOF<.12:f[...,:3]=cv2.addWeighted(f[...,:3],(t-POOF)/.12*.6+.4,np.full_like(f[...,:3],255),.6*(1-(t-POOF)/.12),0)
    # counter
    if i>0:
        k=sum(t>=v+.14 for v in kill.values());h=max([0]+[1-(t-v-.14)/.16 for v in kill.values() if 0<=t-v-.14<.16]);put(f,f"{k}/44",W/2,250,120,RED if h else (255,255,255),1+.16*h);put(f,"COUNTRIES GONE",W/2,345,42)
    else:put(f,"NO COAST = GONE",W/2,300,96,YEL,out(t/.18)*(1+.02*math.sin(t*9)),-3)
    if i==5 and t>T[12][0]:put(f,"0",185,1010,270,(90,240,120),out((t-T[12][0])/.15)*(1+.03*math.sin(t*12)),8*math.sin(t*5))
    if i==6 and t>T[15][0]+.25:put(f,"A NAVY?!",W/2,560,130,YEL,out((t-T[15][0]-.25)/.14),-5)
    if i==7 and t>kill['Bolivia']+.45:put(f,"44/44",W/2,960,260,RED,1.9-.9*out((t-kill['Bolivia']-.45)/.16),-6)
    captions(f,T,PH,t);
    a=min(abs(t-x) for x in cut[1:-1])
    if a<.07 and i!=3:f[...,:3]=cv2.addWeighted(f[...,:3],1-.55*(1-a/.07),np.full_like(f[...,:3],255),.55*(1-a/.07),0)
    return f
def audio():
    m=Mix(END);m.music(T[2][0]-.05,END-.55);m.add(m.noise(T[1][0]+.1,300,5000,lambda u:u**3),0,.16)
    for k in range(6):m.pluck(57+k*2,.1+k*.3,.13)
    m.boom(POOF,.8)
    for x in cut[1:-1]:m.whoosh(x)
    for n,v in kill.items():
        b=n in('Switzerland','Austria','Lesotho','Kazakhstan','Bolivia');m.pop(v,.22 if b else .12,380 if b else 520+hash(n)%200);m.add(m.sweep(1100,180,.32,4),v+.14,.1 if b else .025)
        if b:m.boom(v+.16,.75 if n=='Kazakhstan' else .42)
    for k,x in enumerate((72,76,79,84)):m.ding(T[12][0]+k*.07,x)
    m.add(m.sweep(330,320,.5,1),T[15][0]+.1,.0)
    for k in(0,.34):
        for fr in(147,185):m.add(m.sweep(fr,fr,.3,2.5),T[15][0]+.28+k,.1)
    m.ding(kill['Bolivia']+.5,91,.2);m.boom(kill['Bolivia']+.45,.5);m.finish('n1.wav',T,OFF,'mn1.wav')
if sys.argv[1]=='s':sheet(frame,[.8,POOF+.05,POOF+.3,T[2][0]+.3,T[3][0]+.22,T[6][0]+.75,T[7][0]+.8,T[8][0]+.45,T[8][0]+1.6,T[9][0]+.6,T[10][0]+1.2,T[12][0]+.6,T[14][0]+.7,T[15][0]+.7,END-.35],'n1.png')
else:audio();film(frame,END,'mn1.wav','n1.mp4')
print(END)

import json,sys,numpy as np,soundfile as sf,subprocess,pyworld as pw
from kokoro_onnx import Kokoro
k=Kokoro('kokoro-full.onnx','voices.bin')
FX='highpass=f=80,acompressor=threshold=-20dB:ratio=3.5:attack=6:release=110:makeup=2,equalizer=f=200:t=q:w=1:g=1.5,equalizer=f=3600:t=q:w=1:g=3,equalizer=f=8000:t=q:w=2:g=-1.5'
def say(t,v,s,ex=1.35,up=1.04):
    a,sr=k.create(t,voice=v,speed=s,lang='en-us');nz=np.where(abs(a)>.008)[0];a=a[max(0,nz[0]-300):nz[-1]+1500].astype(np.float64)
    f,tt=pw.harvest(a,sr);f=pw.stonemask(a,f,tt,sr);sp=pw.cheaptrick(a,f,tt,sr);ap=pw.d4c(a,f,tt,sr);v_=f>0;m=np.exp(np.log(f[v_]).mean());g=f.copy();g[v_]=np.clip(m*up*(f[v_]/m)**ex,65,420)
    y=pw.synthesize(g,sp,ap,sr);return y,12*np.log2(f[v_]/m).std(),12*np.log2(g[v_]/m).std()
def build(P,out,v='am_fenrir'):
    o=[];T=[];t=0
    for x,s,g in P:
        a,b,c=say(x,v,s);T.append((round(t,3),round(t+len(a)/24000,3)));o+=[a/abs(a).max()*.8,np.zeros(int(g*24000))];t+=len(a)/24000+g;print(f'{b:.1f}>{c:.1f}',x)
    sf.write('raw.wav',np.concatenate(o),24000);subprocess.run(['ffmpeg','-y','-v','error','-i','raw.wav','-af',FX,'-ar','44100',out+'.wav'],check=True);json.dump(T,open(out+'.json','w'));print(out,t)

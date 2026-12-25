"""voz.wav + palabras.json: reloj del video. Tomas elegidas de Fenrir; la frase 2 se alinea en dos partes."""
import json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
A=Path(__file__).parent; V='am_fenrir'; TOMAS=[1,1,1,2,3,1,1,1,1,2]; TEMPO=1.04
G=json.load(open(A/'guion.json',encoding='utf-8'))
def corta(a,sr):
    v=int(.02*sr); e=np.sqrt(np.convolve(a**2,np.ones(v)/v,'same'))<.012
    best=(0,0); i=0
    m=[]
    while i<len(a):
        if e[i]:
            j=i
            while j<len(a) and e[j]: j+=1
            m.append((j-i,(i+j)//2)); i=j
        else: i+=1
    return sorted(m,reverse=True)
if sys.argv[1]=='trozos':
    a,sr=sf.read(A/'tomas'/V/f'f02_t{TOMAS[1]}.wav')
    print([(round(d/sr,2),round(c/sr,2)) for d,c in corta(a,sr)[:4]], len(a)/sr)
else:
    P=[]; o=[]; t=0
    dat={d['archivo']:d for d in json.load(open(A/f'oido_{V}.json',encoding='utf-8-sig'))}
    ex={d['archivo']:d for d in json.load(open(A/'oido_2.json',encoding='utf-8-sig'))}
    for i,(g,n) in enumerate(zip(G,TOMAS),1):
        a,sr=sf.read(A/'tomas'/V/f'f{i:02}_t{n}.wav')
        ws=[dict(w) for w in (ex if i==2 else dat)[f'f{i:02}_t{n}']['palabras']]
        for w in ws:
            s=(t+w['inicio']-.3)/TEMPO; P.append(dict(frase=i,palabra=w['palabra'],inicio=round(max(0,s),3),fin=round(s+w['dur']/TEMPO,3)))
        z=np.zeros(int(g['pausa']*sr*.8)); o+=[a,z]; t+=(len(a)+len(z))/sr
    sf.write(A/'voz0.wav',np.concatenate(o),sr)
    subprocess.run(['ffmpeg','-y','-v','error','-i',str(A/'voz0.wav'),'-af',f'atempo={TEMPO}',str(A/'voz.wav')],check=True)
    json.dump(P,open(A/'palabras.json','w'),indent=0); print('dura',round(t/TEMPO,2))
    for k in range(1,11): print(k,' '.join(f"{p['palabra']}@{p['inicio']:.2f}" for p in P if p['frase']==k))
    print('fin ultima',P[-1]['fin'])

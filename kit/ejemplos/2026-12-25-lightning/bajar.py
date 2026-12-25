"""Descarga de Poly Haven (CC0): cielo, modelos y texturas, con enlace y licencia en TEXTURAS.md"""
import json, urllib.request
from pathlib import Path
A = Path(__file__).parent/'texturas'; A.mkdir(exist_ok=True)
def web(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'video-assets/1.0'}), timeout=120).read()
def baja(u, d):
    d.parent.mkdir(parents=True, exist_ok=True)
    if not d.exists(): d.write_bytes(web(u))
L = ['# Recursos (todos CC0, https://polyhaven.com/license)']
F = lambda s: json.loads(web(f'https://api.polyhaven.com/files/{s}'))
for h in ('approaching_storm', 'kloppenheim_07_puresky'):
    baja(F(h)['hdri']['4k']['hdr']['url'], A/f'{h}.hdr'); L.append(f'- https://polyhaven.com/a/{h}')
for m, r in (('grass_medium_01', '1k'), ('rubber_boots', '2k'), ('rubber_duck_toy', '1k')):
    b = F(m)['blend'][r]['blend']; baja(b['url'], A/m/f'{m}.blend')
    for k, v in b['include'].items(): baja(v['url'], A/m/k)
    L.append(f'- https://polyhaven.com/a/{m}'); print(m, 'ok')
for t in ('brown_mud_leaves_01', 'weathered_brown_planks'):
    f = F(t)
    for k, n in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough')):
        if k in f: baja(f[k]['2k']['jpg']['url'], A/t/f'{n}.jpg')
    L.append(f'- https://polyhaven.com/a/{t}'); print(t, 'ok')
(A.parent/'TEXTURAS.md').write_text('\n'.join(L)+'\n', encoding='utf-8')

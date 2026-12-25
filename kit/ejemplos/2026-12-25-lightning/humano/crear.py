"""Crea al hombre (inventado) y lo guarda en hombre.blend"""
import bpy, os, sys
from pathlib import Path
A=Path(r'trabajo/humano')
bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.preferences.addon_enable(module='bl_ext.user_default.mpfb')
from bl_ext.user_default.mpfb.services.humanservice import HumanService as HS
from bl_ext.user_default.mpfb.services.targetservice import TargetService as TS
from bl_ext.user_default.mpfb.services.locationservice import LocationService as L
D=Path(L.get_user_data())
m=TS.get_default_macro_info_dict()
m.update(gender=1., age=.58, muscle=.58, weight=.52, proportions=.62, height=.56)
m['race']=dict(asian=.12, caucasian=.70, african=.18)
b=HS.create_human(scale=.1, macro_detail_dict=m)
def busca(c,n,e): 
    r=sorted((D/c/n).glob('*'+e)); print('ASSET',c,n,[x.name for x in r]); return str(r[0])
r=HS.add_builtin_rig(b,'default_no_toes')
HS.set_character_skin(busca('skins',sys.argv[-1] if '--' in sys.argv else 'young_caucasian_male','.mhmat'),b,skin_type='ENHANCED_SSS')
for c,n,t in (('eyes','high-poly','Eyes'),('eyebrows','eyebrow001','Eyebrows'),('eyelashes','eyelashes01','Eyelashes'),('teeth','teeth_base','Teeth'),('tongue','tongue01','Tongue'),('clothes','male_casualsuit06','Clothes')):
    try: HS.add_mhclo_asset(busca(c,n,'.mhclo'),b,asset_type=t,subdiv_levels=1)
    except Exception as e: print('ERR',c,n,repr(e))
for f in (D/'targets'/'faceunits').glob('*'):
    TS.load_target(b,str(f),weight=0.,name=f.name.split('.')[0])
from bl_ext.user_default.mpfb.services.faceservice import FaceService as FS
FS.interpolate_targets(b)
for o in bpy.data.objects: print('OB',o.name,o.type,[round(x,2) for x in o.dimensions],[x.type+':'+x.name for x in o.modifiers],o.parent and o.parent.name)
print('SK',[k.name for k in b.data.shape_keys.key_blocks][:90])
print('VG',[g.name for g in b.vertex_groups if any(s in g.name.lower() for s in ('scalp','hair','head','ear'))])
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(A/'hombre.blend'))

"""Escenas del video 'agua en una bola' (Blender 5.3, Cycles).
Uso: blender -b --factory-startup -P escenas.py -- salida escala(%) muestras escena[,escena...]
Escala real: 1 unidad = 637,1 km. Tierra 10, bola 1.087, gota 0.0441, Luna 2.727 (radios).
Solo el relieve esta exagerado (x20 en el globo).
"""
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

AQUI = Path(__file__).parent
M = AQUI / 'texturas' / 'mapas'
P = AQUI / 'texturas' / 'polyhaven'
R, BOLA, GOTA, LUNA = 10., 692.5 / 637.1, 28.1 / 637.1, 1737.4 / 637.1
KM = 1 / 637.1


# ---------------------------------------------------------------- utilidades
def pos(lat, lon, r=R):
    a, b = math.radians(lat), math.radians(lon)
    return Vector((math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a))) * r


def marco(lat, lon):
    """arriba, este, norte en un punto del globo"""
    up = pos(lat, lon, 1)
    este = Vector((0, 0, 1)).cross(up).normalized()
    return up, este, up.cross(este)


def ruido3(p, semilla, octavas=4, f=1.):
    """ruido suave: suma de ondas en direcciones al azar"""
    g = np.random.default_rng(semilla)
    s, am = np.zeros(len(p), np.float32), 1.
    for _ in range(octavas):
        for _ in range(7):
            d = g.normal(size=3)
            d *= f / np.linalg.norm(d)
            s += am / 7 * np.sin(p @ d.astype(np.float32) + g.uniform(0, 6.28))
        f *= 2.05
        am *= .5
    return s


def malla(nombre, v, caras, mats, uv=None, liso=True):
    me = bpy.data.meshes.new(nombre)
    n = caras.shape[1]
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    me.loops.add(caras.size)
    me.loops.foreach_set('vertex_index', caras.astype(np.int32).ravel())
    me.polygons.add(len(caras))
    me.polygons.foreach_set('loop_start', np.arange(0, caras.size, n, dtype=np.int32))
    if uv is not None:
        me.uv_layers.new(name='uv').data.foreach_set('uv', np.asarray(uv, np.float32)[caras.ravel()].ravel())
    me.update(calc_edges=True)
    me.validate()
    if liso:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    for m in mats if isinstance(mats, list) else [mats]:
        me.materials.append(m)
    o = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def rejilla(nx, ny):
    i = np.arange(nx * ny).reshape(ny, nx)
    return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)


def esfera(nombre, r, mat, seg=256, onda=0., semilla=1, f=3., centro=(0, 0, 0), oct=4):
    lon = np.linspace(-math.pi, math.pi, seg * 2 + 1)
    lat = np.linspace(-math.pi / 2, math.pi / 2, seg + 1)
    a, b = np.meshgrid(lon, lat)
    d = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], -1).reshape(-1, 3).astype(np.float32)
    rr = r * (1 + onda * ruido3(d, semilla, oct, f)) if onda else np.full(len(d), r)
    uv = np.stack([(a.ravel() / math.pi + 1) / 2, b.ravel() / math.pi + .5], -1)
    o = malla(nombre, d * rr[:, None], rejilla(seg * 2 + 1, seg + 1), mat, uv)
    o.location = centro
    return o


def gotas(nombre, centros, radios, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    t = bpy.context.object
    v = np.array([x.co for x in t.data.vertices], np.float32)
    c = np.array([list(x.vertices) for x in t.data.polygons])
    bpy.data.objects.remove(t)
    V, C = [], []
    for i, (p, r) in enumerate(zip(centros, radios)):
        k = 1 + .12 * ruido3(v, i, 2, 2.)
        V.append(v * k[:, None] * r + np.asarray(p, np.float32))
        C.append(c + i * len(v))
    return malla(nombre, np.concatenate(V), np.concatenate(C), mat)


def tubos(nombre, curvas, mat, lados=14):
    """curvas: lista de (puntos Nx3, radios N)"""
    V, C, base = [], [], 0
    for p, r in curvas:
        t = np.gradient(p, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
        ref = np.array([.31, .52, .79])
        u = np.cross(t, ref)
        u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
        w = np.cross(t, u)
        a = np.linspace(0, 2 * math.pi, lados + 1)[None, :, None]
        g = p[:, None] + (u[:, None] * np.cos(a) + w[:, None] * np.sin(a) * .55) * r[:, None, None]
        V.append(g.reshape(-1, 3))
        C.append(rejilla(lados + 1, len(p)) + base)
        base += V[-1].shape[0]
    return malla(nombre, np.concatenate(V), np.concatenate(C), mat)


# ---------------------------------------------------------------- materiales
class Nodos:
    def __init__(self, nombre):
        self.m = bpy.data.materials.new(nombre)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self('OutputMaterial')

    def __call__(self, tipo, **kw):
        n = self.t.nodes.new('ShaderNode' + tipo)
        for k, v in kw.items():
            if hasattr(n, k):
                setattr(n, k, v)
            else:
                n.inputs[k.replace('_', ' ')].default_value = v
        return n

    def une(self, a, b, sal=0, ent=0):
        self.t.links.new(a.outputs[sal] if not hasattr(a, 'is_output') else a, b.inputs[ent])
        return b


_im = {}


def imagen(ruta, datos=False):
    k = str(ruta)
    if k not in _im:
        _im[k] = bpy.data.images.load(k)
        if datos:
            _im[k].colorspace_settings.name = 'Non-Color'
    return _im[k]


def mezcla(n, a, b, fac, modo='MULTIPLY'):
    """mezcla de color; a y b son nodos con salida 0"""
    x = n('Mix', data_type='RGBA', blend_type=modo)
    if isinstance(fac, (int, float)):
        x.inputs[0].default_value = fac
    else:
        n.une(fac, x, 0, 0)
    n.une(a, x, 0, 6)
    n.une(b, x, 0, 7)
    return x


def mat_tierra(img, detalle=0., rug=.92):
    """detalle: tamano (en unidades) de la losa de roca PBR que da textura cercana"""
    n = Nodos('tierra')
    c = n('TexImage', image=imagen(img))
    b = n('BsdfPrincipled', Roughness=rug)
    b.inputs['Specular IOR Level'].default_value = .2
    g = n('TexCoord')
    z = n('TexNoise', Scale=9., Detail=14., Roughness=.62)
    n.une(g, z, 3, 0)
    bu = n('Bump', Strength=.35, Distance=.03)
    n.une(z, bu, 0, 'Height')
    if detalle:
        mp = n('Mapping')
        mp.inputs['Scale'].default_value = [1 / detalle] * 3
        n.une(g, mp, 3, 0)
        d = n('TexImage', image=imagen(P / 'aerial_ground_rock_diff_4k.jpg'), projection='BOX', projection_blend=.3)
        h = n('TexImage', image=imagen(P / 'aerial_ground_rock_disp_4k.jpg', True), projection='BOX', projection_blend=.3)
        n.une(mp, d)
        n.une(mp, h)
        cc = n('BrightContrast', Bright=.32, Contrast=.25)
        bw = n('RGBToBW')
        n.une(d, bw)
        n.une(bw, cc)
        x = mezcla(n, c, cc, .8, 'OVERLAY')
        n.une(x, b, 2, 'Base Color')
        b2 = n('Bump', Strength=.9, Distance=detalle * .05)
        n.une(h, b2, 0, 'Height')
        n.une(bu, b2, 0, 'Normal')
        bu.inputs['Strength'].default_value = .15
        bu = b2
    else:
        n.une(c, b, 0, 'Base Color')
    n.une(bu, b, 0, 'Normal')
    n.une(b, n.out)
    return n.m


def mat_agua(radio, color=(.30, .68, .90), denso=1., rizo=.12, f=9.):
    """agua: refraccion real + absorcion segun el grosor; la sombra deja pasar luz"""
    n = Nodos('agua')
    b = n('BsdfPrincipled', Roughness=.015, IOR=1.333)
    b.inputs['Transmission Weight'].default_value = 1
    b.inputs['Base Color'].default_value = (.93, .98, 1, 1)
    g = n('TexCoord')
    z = n('TexNoise', Scale=f / radio, Detail=5., Roughness=.55)
    n.une(g, z, 3, 0)
    bu = n('Bump', Strength=rizo, Distance=radio * .05)
    n.une(z, bu, 0, 'Height')
    n.une(bu, b, 0, 'Normal')
    lp = n('LightPath')
    tr = n('BsdfTransparent', Color=(.62, .80, .90, 1))
    mx = n('MixShader')
    n.une(lp, mx, 'Is Shadow Ray', 0)
    n.une(b, mx, 0, 1)
    n.une(tr, mx, 0, 2)
    n.une(mx, n.out)
    va = n('VolumeAbsorption', Color=(*color, 1), Density=denso / radio)
    n.une(va, n.out, 0, 'Volume')
    return n.m


def mat_bola(radio, hondo=(.004, .060, .17), claro=(.012, .15, .31), vidrio=.45, rizo=.34, f=15.):
    """1.385 km de agua no dejan pasar la luz: cuerpo azul que la dispersa + piel de agua"""
    n = Nodos('bola')
    g = n('TexCoord')
    z = n('TexNoise', Scale=f / radio, Detail=7., Roughness=.55, Distortion=.25)
    y = n('TexNoise', Scale=1.1 / radio, Detail=3., Roughness=.5, Distortion=.3)
    n.une(g, z, 3, 0)
    n.une(g, y, 3, 0)
    bu = n('Bump', Strength=rizo, Distance=radio * .05)
    n.une(z, bu, 0, 'Height')
    r = n('ValToRGB')
    e = r.color_ramp.elements
    e[0].position, e[0].color = .36, (*hondo, 1)
    e[1].position, e[1].color = .70, (*claro, 1)
    n.une(y, r)
    b = n('BsdfPrincipled', Roughness=.06, IOR=1.333)
    b.inputs['Subsurface Weight'].default_value = .6
    b.inputs['Subsurface Radius'].default_value = (.15, .5, 1.)
    b.inputs['Subsurface Scale'].default_value = radio * .25
    n.une(r, b, 0, 'Base Color')
    n.une(bu, b, 0, 'Normal')
    v = n('BsdfPrincipled', Roughness=.02, IOR=1.333)
    v.inputs['Transmission Weight'].default_value = 1
    v.inputs['Base Color'].default_value = (.45, .80, .95, 1)
    n.une(bu, v, 0, 'Normal')
    m = n('MixShader')
    m.inputs[0].default_value = vidrio
    n.une(b, m, 0, 1)
    n.une(v, m, 0, 2)
    n.une(m, n.out)
    return n.m


def cielo(u, fuerza=1., suelo_c=(.10, .08, .06)):
    """atmosfera vista desde dentro: palida en el horizonte, casi negra arriba"""
    w = bpy.data.worlds.new('cielo')
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    o, b = t.nodes.new('ShaderNodeOutputWorld'), t.nodes.new('ShaderNodeBackground')
    c, d, r = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeVectorMath'), t.nodes.new('ShaderNodeValToRGB')
    k = t.nodes.new('ShaderNodeMapRange')
    d.operation = 'DOT_PRODUCT'
    d.inputs[1].default_value = u
    k.inputs[1].default_value, k.inputs[2].default_value = -.25, 1.
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0., (*suelo_c, 1)
    e[1].position, e[1].color = 1., (.004, .010, .03, 1)
    for q, v in ((.05, (.72, .62, .52)), (.22, (.45, .56, .72)), (.38, (.11, .24, .50)), (.60, (.02, .06, .17))):
        e.new(q).color = (*v, 1)
    t.links.new(c.outputs['Generated'], d.inputs[0])
    t.links.new(d.outputs['Value'], k.inputs[0])
    t.links.new(k.outputs[0], r.inputs[0])
    t.links.new(r.outputs[0], b.inputs[0])
    b.inputs[1].default_value = fuerza
    t.links.new(b.outputs[0], o.inputs[0])
    bpy.context.scene.world = w


def mat_atmosfera(fuerza=1., color=(.25, .5, 1.)):
    n = Nodos('atmosfera')
    lw = n('LayerWeight', Blend=.5)
    r = n('ValToRGB')
    e = r.color_ramp.elements
    e[0].position, e[0].color = .35, (0, 0, 0, 1)
    e[1].position, e[1].color = .97, (0, 0, 0, 1)
    for q, v in ((.60, .05), (.78, .42), (.88, .16)):
        e.new(q).color = (v, v, v, 1)
    n.une(lw, r, 'Facing', 0)
    em = n('Emission', Color=(*color, 1), Strength=fuerza)
    tr = n('BsdfTransparent')
    mx = n('MixShader')
    n.une(r, mx, 0, 0)
    n.une(tr, mx, 0, 1)
    n.une(em, mx, 0, 2)
    n.une(mx, n.out)
    return n.m


def mat_pbr(id_, escala, disp=0.):
    n = Nodos(id_)
    g = n('TexCoord')
    mp = n('Mapping')
    mp.inputs['Scale'].default_value = [1 / escala] * 3
    n.une(g, mp, 3, 0)
    b = n('BsdfPrincipled')
    for mapa, ent, datos in (('diff', 'Base Color', 0), ('rough', 'Roughness', 1)):
        t = n('TexImage', image=imagen(P / f'{id_}_{mapa}_4k.jpg', bool(datos)), projection='BOX', projection_blend=.25)
        n.une(mp, t)
        n.une(t, b, 0, ent)
    h = n('TexImage', image=imagen(P / f'{id_}_disp_4k.jpg', True), projection='BOX', projection_blend=.25)
    n.une(mp, h)
    bu = n('Bump', Strength=1., Distance=disp or escala * .03)
    n.une(h, bu, 0, 'Height')
    n.une(bu, b, 0, 'Normal')
    n.une(b, n.out)
    return n.m


# ---------------------------------------------------------------- piezas
_alt = None


def altura(lat, lon):
    global _alt
    if _alt is None:
        _alt = np.load(M / 'altura.npy').astype(np.float32)
    h, w = _alt.shape
    x = (np.asarray(lon) + 180) / 360 * w - .5
    y = np.clip((90 - np.asarray(lat)) / 180 * h - .5, 0, h - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0).astype(np.float32), (y - y0).astype(np.float32)
    a, b, c, d = _alt[y0, x0 % w], _alt[y0, (x0 + 1) % w], _alt[y0 + 1, x0 % w], _alt[y0 + 1, (x0 + 1) % w]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def tierra(exag=20., img='tierra_seca.jpg', caja=(-90, 90, -180, 180), n=(2161, 1081), detalle=0., nivel=None, extra=0.):
    """nivel: si se da (m), aplana el relieve por debajo (superficie del mar)"""
    la0, la1, lo0, lo1 = caja
    lon, lat = np.meshgrid(np.linspace(lo0, lo1, n[0]), np.linspace(la0, la1, n[1]))
    h = altura(lat, lon)
    if nivel is not None:
        h = np.maximum(h, nivel)
    a, b = np.radians(lat), np.radians(lon)
    d = np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], -1).reshape(-1, 3)
    r = R + h.ravel() / 1000 * KM * exag
    if extra:
        r = r + extra * ruido3((d * R).astype(np.float32), 5, 6, 14.)
    uv = np.stack([(lon.ravel() + 180) / 360, (lat.ravel() + 90) / 180], -1)
    return malla('tierra', d * r[:, None], rejilla(*n), mat_tierra(M / img, detalle), uv)


def suelo(lat, lon, exag=20.):
    return R + float(altura(lat, lon)) / 1000 * KM * exag


def atmosfera(f=1.):
    o = esfera('atmosfera', R * 1.028, mat_atmosfera(f), 128)
    o.visible_shadow = False
    return o


def mundo(estrellas=.5, hdri=None, fuerza=1., giro=0.):
    w = bpy.data.worlds.new('mundo')
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    o, b = t.nodes.new('ShaderNodeOutputWorld'), t.nodes.new('ShaderNodeBackground')
    e, c, m = t.nodes.new('ShaderNodeTexEnvironment'), t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeMapping')
    e.image = bpy.data.images.load(str(P / hdri if hdri else AQUI / 'texturas/nasa/starmap_2020_4k.exr'))
    m.inputs['Rotation'].default_value = (0, 0, giro) if hdri else (.9, .5, giro)
    t.links.new(c.outputs['Generated'], m.inputs[0])
    t.links.new(m.outputs[0], e.inputs[0])
    t.links.new(e.outputs[0], b.inputs[0])
    b.inputs[1].default_value = fuerza if hdri else estrellas
    t.links.new(b.outputs[0], o.inputs[0])
    bpy.context.scene.world = w


def sol(direccion, energia=4.5, color=(1, .95, .88), ang=.6):
    l = bpy.data.lights.new('sol', 'SUN')
    l.energy, l.color, l.angle = energia, color, math.radians(ang)
    o = bpy.data.objects.new('sol', l)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector(direccion).to_track_quat('Z', 'Y')
    bpy.context.scene.collection.objects.link(o)
    return o


def panel(donde, hacia, tam, energia, color=(.75, .88, 1)):
    """luz de estudio suave: dibuja el borde del agua"""
    l = bpy.data.lights.new('panel', 'AREA')
    l.size, l.energy, l.color = tam, energia, color
    o = bpy.data.objects.new('panel', l)
    o.location = donde
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (Vector(donde) - Vector(hacia)).to_track_quat('Z', 'Y')
    bpy.context.scene.collection.objects.link(o)
    return o


def camara(donde, mira, lente, foco=None, ap=.01, arriba=(0, 0, 1), dy=0.):
    """dy > 0 sube el sujeto en el cuadro"""
    d = bpy.data.cameras.new('cam')
    d.lens, d.clip_start, d.clip_end, d.shift_y = lente, .0005, 500, -dy
    o = bpy.data.objects.new('cam', d)
    donde, z = Vector(donde), (Vector(donde) - Vector(mira)).normalized()
    x = Vector(arriba).cross(z).normalized()
    y = z.cross(x)
    from mathutils import Matrix
    o.matrix_world = Matrix.Translation(donde) @ Matrix((x, y, z)).transposed().to_4x4()
    if foco is not None:
        d.dof.use_dof = True
        d.dof.focus_distance = (Vector(foco) - donde).length
        d.dof.aperture_fstop = max(.001, lente / 1000 / (ap * d.dof.focus_distance))
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def desde(p, lat, lon, arr, est, nor):
    u, e, n = marco(lat, lon)
    return p + u * arr + e * est + n * nor


def salpicadura(c, r, n, rmin, rmax, g0, g1, semilla=0):
    """centros y radios de gotas alrededor de una bola"""
    g = np.random.default_rng(semilla)
    d = g.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    dist = r * (rmin + (rmax - rmin) * g.random(n) ** 1.7)
    return np.array(c) + d * dist[:, None], g0 + (g1 - g0) * g.random(n) ** 4


def chorros(origenes, bola, r, n_pts=90, grosor=.05, giro=1.3, semilla=2, base=True):
    """hilos de agua que suben del globo y se enroscan hacia la bola"""
    g = np.random.default_rng(semilla)
    b, C = np.array(bola), []
    eje = b / np.linalg.norm(b)
    for o in origenes:
        o = np.array(o, float)
        s = np.linspace(0, 1, n_pts)[:, None]
        alto = o * (1 + .10 + .05 * g.random())
        fin = b - eje * r * .2 + g.normal(size=3) * r * .35
        ctrl = alto * (1 - .4) + b * .4 + np.cross(eje, o - b) * giro * .22
        p = (1 - s) ** 3 * o + 3 * (1 - s) ** 2 * s * alto + 3 * (1 - s) * s ** 2 * ctrl + s ** 3 * fin
        p += .05 * np.sin(s * g.uniform(8, 20) + g.uniform(0, 6)) * g.normal(size=3) * np.sin(s * math.pi)
        k = s[:, 0]
        rad = grosor * g.uniform(.45, 1.3) * (.35 + 1.0 * (1 - k) ** 2 + .5 * k) * (1 + .4 * np.sin(k * g.uniform(25, 60) + g.uniform(0, 6)))
        if base:
            rad[:3] *= [2.6, 2.0, 1.4]
        else:
            rad *= np.clip(k * 5, .03, 1)
        rad[-1] *= .1
        C.append((p, np.maximum(rad, .004)))
    return C


# ---------------------------------------------------------------- escenas
LAT, LON = 43., -88.   # donde queda la gota: Grandes Lagos


def e1():
    """La bola flota sobre la Tierra seca"""
    mundo(.35)
    tierra()
    atmosfera(1.1)
    la, lo = 24, -48
    b = pos(la, lo, R + 2.3)
    esfera('bola', BOLA, mat_bola(BOLA), 320, .012, 4, 3.2, b, 5)
    c = desde(b, la, lo, 1.4, 3.2, -8.0)
    sol(desde(Vector(), la, lo, .75, .9, -.25), 5)
    panel(desde(b, la, lo, 3, -4, 2), b, 3, 500)
    camara(c, desde(b, la, lo, -.55, 0, 0), 48, b, .02, marco(la, lo)[0])


def e2():
    """El oceano se desprende en hilos"""
    mundo(.35)
    la, lo = 8, -36
    tierra(img='tierra_mojada.jpg', nivel=0)
    atmosfera(1.1)
    b = pos(la + 44, lo + 4, R + 5.6)
    esfera('bola', BOLA * .86, mat_bola(BOLA), 300, .03, 8, 3., b, 5)
    g = np.random.default_rng(11)
    ori = []
    while len(ori) < 40:
        a, o = la + g.uniform(-34, 48), lo + g.uniform(-32, 30)
        if altura(a, o) < -800:
            ori.append(pos(a, o, R))
    ag = mat_agua(.25, (.30, .68, .92), .5, .2, 5)
    tubos('hilos', chorros(ori, b, BOLA, grosor=.13), ag, 18)
    c, r = salpicadura(b, BOLA, 320, 1.05, 3.2, .015, .11, 4)
    gotas('gotas', c, r, ag)
    sol(desde(Vector(), la, lo, .8, -.75, .5), 5)
    panel(desde(b, la, lo, 2, 6, 1), b, 4, 900)
    camara(pos(la - 2, lo - 8, 43), pos(la + 26, lo + 1, 8.2), 48, b, .012)


def e3():
    """Fondo marino seco a ras de suelo (metros)"""
    mundo(hdri='goegap_4k.hdr', fuerza=.42, giro=2.2)
    g = np.random.default_rng(5)
    n = 900
    x, y = np.meshgrid(np.linspace(-90, 90, n), np.linspace(-6, 260, n))
    p = np.stack([x.ravel(), y.ravel(), np.zeros(n * n)], -1).astype(np.float32)
    lejos = np.clip((p[:, 1] - 45) / 120, 0, 1)
    cresta = 1 - np.abs(ruido3(p * .045, 3, 5, 1.)) * 1.6
    valle = np.clip((np.abs(p[:, 0] - 6 * np.sin(p[:, 1] * .03)) - 9) / 40, 0, 1)
    p[:, 2] = .10 * ruido3(p, 9, 3, .35) + lejos * valle * (18 + 30 * np.clip(cresta, 0, 1)) + valle * 3 * np.clip(cresta, 0, 1)
    lo = mat_pbr('mud_cracked_dry_riverbed_002', 5.5, .16)
    malla('fondo', p, rejilla(n, n), lo)
    # restos de coral muerto y rocas
    ro = mat_pbr('aerial_ground_rock', 3., .1)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1)
    t = bpy.context.object
    v = np.array([q.co for q in t.data.vertices], np.float32)
    f = np.array([list(q.vertices) for q in t.data.polygons])
    bpy.data.objects.remove(t)
    V, C = [], []
    for i in range(46):
        s = .12 + 1.5 * g.random() ** 5
        q = v * (1 + .38 * ruido3(v, i, 5, 1.6))[:, None] * s * np.array([1, 1.1, .62], np.float32)
        yy = g.uniform(4, 75)
        q += np.array([g.uniform(-.42, .42) * (yy + 5), yy, s * .1], np.float32)
        V.append(q)
        C.append(f + i * len(v))
    malla('rocas', np.concatenate(V), np.concatenate(C), ro)
    # ultimo charco
    a = np.linspace(0, 2 * math.pi, 200, endpoint=False)
    borde = np.stack([np.cos(a), np.sin(a), a * 0], -1)
    k = 1 + .35 * ruido3(borde.astype(np.float32), 21, 3, 1.5)
    ch = np.concatenate([[[0, 0, 0]], borde * k[:, None] * [2.3, 3.6, 0]]) + [.5, 13, .035]
    i = np.arange(200)
    malla('charco', ch, np.stack([i * 0, i + 1, (i + 1) % 200 + 1], -1), mat_agua(1., rizo=.02, denso=.1))
    # neblina
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 130, 24))
    o = bpy.context.object
    o.scale = (220, 290, 50)
    m = Nodos('neblina')
    m.une(m('VolumeScatter', Color=(1, .80, .60, 1), Density=.0032, Anisotropy=.45), m.out, 0, 'Volume')
    o.data.materials.append(m.m)
    sol((-.75, .55, .33), 7., (1, .74, .48), 1)
    camara((0, -1.5, 1.15), (.4, 14, 1.5), 35, (.3, 9, 0), .006)


def e4():
    """La bola se cierra: 860 millas"""
    mundo(.35)
    la, lo = 8, 72
    tierra()
    atmosfera(1.1)
    b = pos(la, lo, R + 3.2)
    esfera('bola', BOLA, mat_bola(BOLA), 340, .022, 12, 3.4, b, 6)
    g = np.random.default_rng(6)
    ori = [np.array(pos(la + g.uniform(-13, 16), lo + g.uniform(-13, 13), R)) for _ in range(16)]
    fino = mat_agua(.12, denso=.35, f=5)
    tubos('hilos', chorros(ori, b, BOLA, grosor=.085, semilla=5, base=False), fino)
    c, r = salpicadura(b, BOLA, 170, 1.06, 2.2, .008, .06, 9)
    gotas('gotas', c, r, fino)
    sol(desde(Vector(), la, lo, .55, -1, .35), 5)
    panel(desde(b, la, lo, 2, 5, -1), b, 4, 600)
    camara(desde(b, la, lo, .9, -1.8, -9.6), desde(b, la, lo, -.35, 0, 0), 50, b, .02, marco(la, lo)[0])


def e5():
    """La Luna abierta como un cuenco: caben 15 (por volumen)"""
    mundo(.35)
    n = Nodos('luna')
    c = n('TexImage', image=imagen(M / 'luna.jpg'))
    b = n('BsdfPrincipled', Roughness=.95)
    b.inputs['Specular IOR Level'].default_value = .1
    hs = n('HueSaturation', Value=.42)
    n.une(c, hs, 0, 'Color')
    n.une(hs, b, 0, 'Base Color')
    n.une(b, n.out)
    q = Nodos('corte')
    gg = q('TexCoord')
    z = q('TexNoise', Scale=5., Detail=12.)
    q.une(gg, z, 3, 0)
    rp = q('ValToRGB')
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.05, .045, .04, 1), (.24, .21, .19, 1)
    q.une(z, rp)
    bb = q('BsdfPrincipled', Roughness=.85)
    q.une(rp, bb, 0, 'Base Color')
    bu = q('Bump', Strength=.6, Distance=.06)
    q.une(z, bu, 0, 'Height')
    q.une(bu, bb, 0, 'Normal')
    q.une(bb, q.out)
    # cascara: media esfera trasera (y > -0.45) con pared
    ycor, ri = -.45, LUNA * .93
    nx, ny = 1400, 700

    def media(r, img):
        th = np.linspace(0, math.pi * 2, nx)
        ph = np.linspace(0, math.pi - math.acos(min(1, -ycor / r)), ny)  # desde +y hasta el corte
        a, p = np.meshgrid(th, ph)
        d = np.stack([np.sin(p) * np.cos(a), np.cos(p), np.sin(p) * np.sin(a)], -1).reshape(-1, 3)
        rr = np.full(len(d), r)
        lon = np.degrees(np.arctan2(d[:, 0], d[:, 1])) + 115
        lat = np.degrees(np.arcsin(np.clip(d[:, 2], -1, 1)))
        if img:
            l = np.load(M / 'luna_altura.npy')
            h = l[np.clip(((90 - lat) / 180 * l.shape[0]).astype(int), 0, l.shape[0] - 1), ((lon + 180) / 360 * l.shape[1]).astype(int) % l.shape[1]]
            rr = rr + h / 1000 * KM * 4
        return d * rr[:, None], np.stack([(lon + 180) / 360, (lat + 90) / 180], -1), rejilla(nx, ny)

    v, uv, f = media(LUNA, True)
    malla('luna', v, f, n.m, uv)
    v2, uv2, f2 = media(ri, False)
    malla('interior', v2, f2[:, ::-1], q.m, uv2)
    malla('borde', np.concatenate([v[-nx:], v2[-nx:]]), rejilla(nx, 2), q.m)
    # agua hasta un nivel (15 de 15,8 partes)
    ra, zt = ri * .996, ri * .72
    k = 420
    uu, ww = np.meshgrid(np.linspace(-1, 1, k), np.linspace(-1, 1, k))
    s = esfera('agua', ra, mat_bola(LUNA * .9, (.006, .085, .22), (.014, .19, .37), .25, .16, 11.), 300)
    co = np.empty(len(s.data.vertices) * 3, np.float32)
    s.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    zmax = zt + .02 * ruido3(co, 3, 3, 3.)
    alto = co[:, 2] > zmax
    co[alto, 2] = zmax[alto]
    fr = co[:, 1] < ycor + .02
    co[fr, 1] = ycor + .02
    s.data.vertices.foreach_set('co', co.ravel())
    s.data.update()
    b = Vector((-.9, -1.2, LUNA + 1.35))
    esfera('bola', BOLA, mat_bola(BOLA), 300, .02, 6, 3.2, b, 5)
    fino = mat_agua(.12, denso=.35, f=5)
    c, r = salpicadura((-.1, -.1, zt + .25), .8, 120, .2, 1.7, .01, .06, 3)
    gotas('gotas', c, r, fino)
    sol((.55, -.70, .75), 2.6)
    panel((9, 2, 5), (0, 0, 0), 5, 900)
    camara((16.5, -18.5, 6.8), (.0, 0, .75), 78, (0, ycor, .6), .012)


def e6():
    """97 % oceano: cuerpo oscuro y casquete claro del 3 % del volumen"""
    mundo(.35)
    la, lo = 24, -48
    tierra()
    atmosfera(1.1)
    b = pos(la, lo, R + 3)
    u = marco(la, lo)[0]
    corte = BOLA * (1 - 2 * .1036)   # casquete con 3 % del volumen
    for nombre, mat, arriba, sube in (('oceano', mat_bola(BOLA, (.002, .022, .085), (.008, .10, .25), .22), False, 0),
                                      ('dulce', mat_bola(BOLA, (.05, .42, .62), (.14, .62, .80), .55), True, .10)):
        o = esfera(nombre, BOLA, mat, 340, .010, 4, 3.2, b, 5)
        co = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        z = np.maximum(co[:, 2], corte) if arriba else np.minimum(co[:, 2], corte)
        # al aplanar, los puntos del otro lado se recogen dentro del disco
        otro = co[:, 2] < corte if arriba else co[:, 2] > corte
        rc = math.sqrt(BOLA ** 2 - corte ** 2)
        rho = np.linalg.norm(co[:, :2], axis=1) + 1e-6
        co[otro, :2] *= np.minimum(1, rc / rho[otro])[:, None]
        co[:, 2] = z + sube
        o.data.vertices.foreach_set('co', co.ravel())
        o.data.update()
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = u.to_track_quat('Z', 'Y')
    sol(desde(Vector(), la, lo, .6, 1, -.35), 5.5)
    panel(desde(b, la, lo, 2.5, -4, 1), b, 4, 900)
    camara(desde(b, la, lo, 1.9, -4.5, -13.5), desde(b, la, lo, -.12, 0, 0), 82, b, .03, u)


def e7():
    """La bola se deshace y caemos hacia la Tierra"""
    mundo(.35)
    tierra()
    atmosfera(1.0)
    b = pos(LAT - 6, LON + 4, R + 5.2)
    c1, r1 = salpicadura(b, BOLA, 900, .3, 3.6, .012, .17, 1)
    c2, r2 = salpicadura(b, BOLA, 60, .1, 1.7, .08, .34, 2)
    gotas('gotas', np.concatenate([c1, c2]), np.concatenate([r1, r2]), mat_agua(.2, (.08, .40, .72), .8, .12, 4))
    sol(desde(Vector(), LAT, LON, .8, .9, -.2), 5)
    panel(desde(b, LAT, LON, 2, -5, -2), b, 4, 900)
    u, e, n = marco(LAT, LON)
    camara(b + u * 9.5 - n * 3.6 + e * .6, pos(LAT + 3, LON, R), 38, b + u * .8, .02, n)


def terreno_cerca(n=(2200, 2000), medio=(6.5, 7.5), exag=9., extra=.0022, detalle=.09):
    o = tierra(exag, caja=(LAT - medio[0], LAT + medio[0], LON - medio[1], LON + medio[1]), n=n, detalle=detalle, extra=extra)
    return o


def e8():
    """Una gota diminuta sobre el continente"""
    mundo(.35)
    tierra(12, caja=(6, 86, -165, -11), n=(3400, 2200), detalle=.8)
    atmosfera(.35)
    s = suelo(LAT, LON, 12)
    g = pos(LAT, LON, s + GOTA * 1.05)
    esfera('gota', GOTA, mat_bola(GOTA, (.01, .20, .45), (.03, .38, .65), .72, .10, 6.), 128, .006, 2, 3., g)
    u, e, n = marco(LAT, LON)
    sol(u * .5 + e * .85 - n * .25, 6)
    panel(g + u * .5 - e * .3, g, .25, 5.0)
    camara(g + u * 1.55 - n * 1.5, g + n * .06, 50, g, .02, n)


def e9():
    """35 millas: la gota de cerca"""
    cielo(pos(LAT, LON, 1), 1.)
    terreno_cerca(n=(2400, 2400), medio=(13, 15))
    s = suelo(LAT, LON, 9)
    g = pos(LAT, LON, s + GOTA * .97)
    esfera('gota', GOTA, mat_agua(GOTA, (.25, .70, .95), .55, .05), 300, .010, 2, 3., g, 5)
    u, e, n = marco(LAT, LON)
    sol(u * .42 - e * .75 + n * .5, 5.5, (1, .86, .70))
    panel(g + u * .12 + e * .16 - n * .1, g, .12, .10)
    camara(g + u * .125 - n * .40 + e * .06, g + u * -.004, 66, g, .02, u)


def e10():
    """Rasante por un cauce seco hacia la gota"""
    cielo(pos(LAT, LON, 1), 1.)
    terreno_cerca(detalle=.06)
    s = suelo(LAT, LON, 9)
    g = pos(LAT, LON, s + GOTA * .97)
    esfera('gota', GOTA, mat_agua(GOTA, (.25, .70, .95), .55, .05), 300, .010, 2, 3., g, 5)
    u, e, n = marco(LAT, LON)
    sol(u * .24 + e * .55 + n * .8, 5.5, (1, .78, .56))
    c = pos(LAT - 2.6, LON - .8, suelo(LAT - 2.6, LON - .8, 9) + .045)
    camara(c, g - u * .012, 40, g, .012, u)


def e11():
    """La gota delante y la bola detras, a la misma escala"""
    cielo(pos(LAT, LON, 1), 1.)
    terreno_cerca(n=(2400, 2400), medio=(16, 18), exag=9.)
    s = suelo(LAT, LON, 9)
    g = pos(LAT, LON, s + GOTA * .97)
    esfera('gota', GOTA, mat_agua(GOTA, (.25, .70, .95), .55, .05), 300, .010, 2, 3., g, 5)
    u, e, n = marco(LAT, LON)
    b = g + n * 3.3 + u * 1.25 + e * .05
    esfera('bola', BOLA, mat_bola(BOLA), 320, .012, 4, 3.2, b, 5)
    sol(u * .5 - e * .8 - n * .15, 5.5)
    panel(b + u * 2 + e * 3 - n * 1, b, 2.5, 260)
    camara(g - n * .52 + u * .085 + e * .02, g + n * .5 + u * .17, 36, g, .008, u)


# ---------------------------------------------------------------- render
def prepara(escala, muestras):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _im.clear()
    S = bpy.context.scene
    S.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'OPTIX'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'OPTIX'
    c = S.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'GPU', muestras, True, .015
    c.use_denoising, c.denoiser, c.denoising_use_gpu = True, 'OPENIMAGEDENOISE', True
    c.max_bounces, c.transmission_bounces, c.transparent_max_bounces, c.diffuse_bounces = 12, 12, 12, 3
    c.sample_clamp_indirect = 6
    c.caustics_reflective = c.caustics_refractive = False
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1080, 1920, escala
    S.render.fps = 30
    S.view_settings.view_transform = 'AgX'
    S.view_settings.look = 'AgX - Medium High Contrast'
    S.render.image_settings.file_format = 'PNG'
    return S


if __name__ == '__main__':
    sal, escala, muestras, cuales = sys.argv[sys.argv.index('--') + 1:][:4]
    Path(sal).mkdir(parents=True, exist_ok=True)
    for k in cuales.split(','):
        t = time.time()
        S = prepara(int(escala), int(muestras))
        try:
            globals()['e' + k]()
            t1 = time.time()
            S.render.filepath = str(Path(sal) / f'e{int(k):02}.png')
            bpy.ops.render.render(write_still=True)
            print(f'ESCENA {k}: montaje {t1 - t:.1f}s render {time.time() - t1:.1f}s', flush=True)
        except Exception:
            import traceback
            print(f'FALLO {k}: ' + traceback.format_exc(), flush=True)

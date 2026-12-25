"""Piezas del video del rayo (Blender 5.3, Cycles): campo, muneco de pruebas, rayo, humo, objetos. Metros reales."""
import math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

A = Path(__file__).parent
T = A/'texturas'
_im = {}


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
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'GPU', muestras, True, .03
    c.use_denoising, c.denoiser, c.denoising_use_gpu = True, 'OPENIMAGEDENOISE', True
    c.max_bounces, c.transparent_max_bounces, c.diffuse_bounces, c.glossy_bounces = 6, 24, 2, 3
    c.sample_clamp_indirect, c.sample_clamp_direct = 4, 0
    c.caustics_reflective = c.caustics_refractive = False
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1080, 1920, escala
    S.render.fps = 30
    S.view_settings.view_transform = 'AgX'
    S.view_settings.look = 'AgX - Medium High Contrast'
    S.render.image_settings.file_format = 'PNG'
    return S


def imagen(r, datos=False):
    k = str(r)
    if k not in _im:
        _im[k] = bpy.data.images.load(k)
        if datos:
            _im[k].colorspace_settings.name = 'Non-Color'
    return _im[k]


class N:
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

    def u(self, a, b, sal=0, ent=0):
        self.t.links.new(a.outputs[sal], b.inputs[ent])
        return b

    def mate(self, op, a, b=None):
        n = self('Math', operation=op)
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                self.t.links.new(x, n.inputs[i])
        return n.outputs[0]

    def color(self, fac, a, b):
        x = self('Mix', data_type='RGBA')
        for i, v in ((0, fac), (6, a), (7, b)):
            if isinstance(v, (int, float, tuple)):
                x.inputs[i].default_value = v
            else:
                self.t.links.new(v, x.inputs[i])
        return x.outputs[2]


def plano(nombre, c, rug=.5, metal=0., capa=0.):
    n = N(nombre)
    b = n('BsdfPrincipled', Roughness=rug, Metallic=metal)
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Coat Weight'].default_value = capa
    n.u(b, n.out)
    return n.m


def luz(nombre, c, f):
    n = N(nombre)
    n.u(n('Emission', Color=(*c, 1), Strength=f), n.out)
    return n.m


def malla(nombre, v, caras, mat, uv=None, padre=None, liso=True):
    me = bpy.data.meshes.new(nombre)
    caras = np.asarray(caras, np.int32)
    n = caras.shape[1]
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    me.loops.add(caras.size)
    me.loops.foreach_set('vertex_index', caras.ravel())
    me.polygons.add(len(caras))
    me.polygons.foreach_set('loop_start', np.arange(0, caras.size, n, dtype=np.int32))
    if uv is not None:
        me.uv_layers.new(name='uv').data.foreach_set('uv', np.asarray(uv, np.float32)[caras.ravel()].ravel())
    me.update(calc_edges=True)
    if liso:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(o)
    if padre:
        o.parent = padre
    return o


def rej(nx, ny):
    i = np.arange(nx * ny).reshape(ny, nx)
    return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)


def perfil(nombre, sec, mat, padre=None, seg=40, anillos=48, e=2.3):
    """solido de secciones (z, rx, ry, cx, cy) suavizadas; los extremos se cierran redondos"""
    s = np.array([list(x) + [0] * (5 - len(x)) for x in sec], float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s[:, :3], axis=0), axis=1))]
    q = np.linspace(0, d[-1], anillos)
    g = np.stack([np.interp(q, d, s[:, i]) for i in range(5)], 1)
    for _ in range(3):
        h = g.copy()
        h[1:-1] = (g[:-2] + 2 * g[1:-1] + g[2:]) / 4
        g = h
    a = np.linspace(0, 2 * math.pi, seg + 1)
    ca, sa = np.cos(a), np.sin(a)
    X = np.sign(ca) * abs(ca) ** (2 / e)
    Y = np.sign(sa) * abs(sa) ** (2 / e)
    v = np.stack([g[:, 3:4] + g[:, 1:2] * X, g[:, 4:5] + g[:, 2:3] * Y, np.repeat(g[:, :1], seg + 1, 1)], -1)
    uv = np.stack(np.meshgrid(a / 2 / math.pi, np.linspace(0, 1, anillos)), -1)
    c = rej(seg + 1, anillos)
    if s[-1, 0] < s[0, 0]:
        c = c[:, ::-1]
    return malla(nombre, v.reshape(-1, 3), c, mat, uv.reshape(-1, 2), padre)


def bola(nombre, r, mat, padre=None, p=(0, 0, 0), k=(1, 1, 1), seg=32):
    a, b = np.meshgrid(np.linspace(-math.pi, math.pi, seg * 2 + 1), np.linspace(-math.pi / 2, math.pi / 2, seg + 1))
    v = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], -1).reshape(-1, 3) * r * np.array(k)
    o = malla(nombre, v, rej(seg * 2 + 1, seg + 1), mat, np.stack([a / 6.2832 + .5, b / 3.1416 + .5], -1).reshape(-1, 2), padre)
    o.location = p
    return o


def caja(nombre, tam, mat, p=(0, 0, 0), padre=None, bisel=.008):
    x, y, z = np.array(tam) / 2
    v = [(i, j, k) for i in (-x, x) for j in (-y, y) for k in (-z, z)]
    c = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = malla(nombre, v, c, mat, None, padre, False)
    if bisel:
        m = o.modifiers.new('b', 'BEVEL')
        m.width, m.segments = bisel, 2
    o.location = p
    return o


def vacio(nombre, p=(0, 0, 0), padre=None):
    o = bpy.data.objects.new(nombre, None)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.parent = p, padre
    return o


# ------------------------------------------------------------------ campo
def mundo(f=1., giro=0.):
    w = bpy.data.worlds.new('w')
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    o, b, e = (t.nodes.new('ShaderNode' + x) for x in ('OutputWorld', 'Background', 'TexEnvironment'))
    c, m = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeMapping')
    e.image = imagen(T/('kloppenheim_07_puresky.hdr' if giro == 150 else 'cielo.exr'))
    m.inputs['Rotation'].default_value[2] = math.radians(giro)
    b.name = 'fondo'
    b.inputs[1].default_value = f
    for x, y in ((c.outputs['Generated'], m.inputs[0]), (m.outputs[0], e.inputs[0]), (e.outputs[0], b.inputs[0]), (b.outputs[0], o.inputs[0])):
        t.links.new(x, y)
    bpy.context.scene.world = w
    return b.inputs[1]


def pbr(id_, escala, tinte=(1, 1, 1), giro=0.):
    n = N(id_)
    g, m = n('TexCoord'), n('Mapping')
    m.inputs['Scale'].default_value = [1 / escala] * 3
    m.inputs['Rotation'].default_value[1] = giro
    n.u(g, m, 3, 0)
    b = n('BsdfPrincipled')
    d = n('TexImage', image=imagen(T/id_/'diff.jpg'), projection='BOX', projection_blend=.2)
    n.u(m, d)
    x = n('Mix', data_type='RGBA', blend_type='MULTIPLY')
    x.inputs[0].default_value = 1
    x.inputs[7].default_value = (*tinte, 1)
    n.u(d, x, 0, 6)
    n.u(x, b, 2, 'Base Color')
    r = n('TexImage', image=imagen(T/id_/'rough.jpg', True), projection='BOX', projection_blend=.2)
    n.u(m, r)
    n.u(r, b, 0, 'Roughness')
    bu = n('Bump', Strength=.6, Distance=.02)
    n.u(d, bu, 0, 'Height')
    n.u(bu, b, 0, 'Normal')
    n.u(b, n.out)
    return n.m


def losetas():
    """3 losetas de 2x2 m de hierba real (Poly Haven), unidas"""
    with bpy.data.libraries.load(str(T/'grass_medium_01'/'grass_medium_01.blend')) as (a, b):
        b.objects = [x for x in a.objects if 'geonodes' not in x and 'LOD1' in x and 'tiny' not in x and 'tall' not in x]
    pz = [(o.name, o.data) for o in b.objects]
    out = []
    for k in range(3):
        g = np.random.default_rng(k)
        V, C, UV, M, base, mats = [], [], [], [], 0, []
        for i in range(330):
            _, me = pz[g.integers(len(pz))]
            v = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', v)
            s, r = g.uniform(.7, 1.25), g.uniform(0, 6.28)
            v = v.reshape(-1, 3) * s
            v = np.c_[v[:, 0] * math.cos(r) - v[:, 1] * math.sin(r), v[:, 0] * math.sin(r) + v[:, 1] * math.cos(r), v[:, 2]]
            v[:, :2] += g.uniform(-1, 1, 2)
            me.calc_loop_triangles()
            q = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get('loops', q)
            lv = np.empty(len(me.loops), np.int32)
            me.loops.foreach_get('vertex_index', lv)
            uv = np.empty(len(me.loops) * 2, np.float32)
            me.uv_layers[0].data.foreach_get('uv', uv)
            V.append(v)
            C.append(lv[q].reshape(-1, 3) + base)
            UV.append(uv.reshape(-1, 2)[q])
            base += len(v)
        o = malla(f'loseta{k}', np.concatenate(V), np.concatenate(C), pz[0][1].materials[0])
        o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(UV).ravel())
        out.append(o.data)
        bpy.data.objects.remove(o)
    m = pz[0][1].materials[0]
    for x in m.node_tree.nodes:
        if x.type == 'BSDF_PRINCIPLED' and x.inputs['Base Color'].links:
            y = x.inputs['Base Color'].links[0].from_socket
            h = m.node_tree.nodes.new('ShaderNodeHueSaturation')
            h.inputs['Value'].default_value, h.inputs['Saturation'].default_value = 4.2, 1.1
            m.node_tree.links.new(y, h.inputs['Color'])
            m.node_tree.links.new(h.outputs[0], x.inputs['Base Color'])
    return out


def campo(fz=1., giro=0., hierba=26, limpio=()):
    """cielo de tormenta, suelo, hierba y linea de arboles. limpio: (x, y, r) sin hierba"""
    cielo = mundo(fz, giro)
    malla('suelo', [(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [(0, 1, 2, 3)], pbr('brown_mud_leaves_01', 2.2, (.12, .19, .06)))
    L = losetas()
    g = np.random.default_rng(5)
    for i in range(-hierba // 2, hierba // 2):
        for j in range(-5, hierba):
            x, y = i * 1.8 + .9, j * 1.8
            if any((x - a) ** 2 + (y - b) ** 2 < r * r for a, b, r in limpio):
                continue
            o = bpy.data.objects.new('h', L[g.integers(3)])
            o.location = (x, y, 0)
            o.rotation_euler[2] = g.integers(4) * math.pi / 2 + g.uniform(-.2, .2)
            o.scale = (1, 1, g.uniform(.7, 1.15))
            bpy.context.scene.collection.objects.link(o)
    # linea de arboles lejana
    a = np.linspace(-2.2, 2.2, 1400)
    h = sum(g.uniform(.5, 1) * np.abs(np.sin(a * f + g.uniform(0, 6))) / f ** .45 for f in (7, 17, 41, 97, 230, 480)) * 5 + 2
    v = np.r_[np.c_[np.sin(a) * 260, np.cos(a) * 260, 0 * a - 1], np.c_[np.sin(a) * 260, np.cos(a) * 260, h]]
    malla('arboles', v, rej(1400, 2), plano('arboles', (.012, .02, .016), 1.))
    return cielo


def foco(nombre, tipo, p, mira, w, tam=1., c=(1, 1, 1)):
    d = bpy.data.lights.new(nombre, tipo)
    d.energy, d.color = w, c
    if tipo == 'AREA':
        d.size = tam
    elif tipo == 'SUN':
        d.angle = tam
    else:
        d.shadow_soft_size = tam
    o = bpy.data.objects.new(nombre, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = p
    o.rotation_euler = (Vector(mira) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    return o


def camara(p, mira, mm=50, f=2.8, foco_en=None):
    d = bpy.data.cameras.new('cam')
    d.lens, d.sensor_fit, d.sensor_width, d.sensor_height = mm, 'VERTICAL', 24, 36
    d.dof.use_dof, d.dof.aperture_fstop = True, f
    o = bpy.data.objects.new('cam', d)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    mueve(o, p, mira, foco_en)
    return o


def mueve(o, p, mira, foco_en=None):
    o.location = p
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (Vector(mira) - Vector(p)).to_track_quat('-Z', 'Y')
    o.data.dof.focus_distance = (Vector(foco_en or mira) - Vector(p)).length


# ------------------------------------------------------------------ muneco
def mat_plastico(nombre='plastico', marca=None, tatuaje=False, base=(.93, .52, .035)):
    """plastico amarillo; marca=(x, z, r) pinta el blanco de pruebas; 'hollin' 0..1"""
    n = N(nombre)
    g = n('TexCoord')
    col = (*base, 1)
    if marca:
        s = n('SeparateXYZ')
        n.u(g, s, 3, 0)
        x = n.mate('SUBTRACT', s.outputs[0], marca[0])
        z = n.mate('SUBTRACT', s.outputs[2], marca[1])
        d = n.mate('SQRT', n.mate('ADD', n.mate('MULTIPLY', x, x), n.mate('MULTIPLY', z, z)))
        den = n.mate('MULTIPLY', n.mate('LESS_THAN', d, marca[2]), n.mate('LESS_THAN', s.outputs[1], 0.))
        cu = n.mate('GREATER_THAN', n.mate('MULTIPLY', x, z), 0.)
        col = n.color(den, col, n.color(cu, (.012, .012, .014, 1), (.85, .85, .82, 1)))
    if tatuaje:
        im = n('TexImage', image=imagen(A/'figura.png', True), extension='CLIP')
        mp = n('Mapping')
        n.u(g, mp, 2, 0)
        mp.inputs['Location'].default_value[0] = tatuaje
        n.u(mp, im)
        sep = n('SeparateColor')
        n.u(im, sep)
        k = n('Value')
        k.name = 'tatuaje'
        k.outputs[0].default_value = 0
        # verde = orden de aparicion
        ver = n.mate('MULTIPLY', sep.outputs[0], n.mate('LESS_THAN', sep.outputs[1], k.outputs[0]))
        col = n.color(ver, col, (.36, .012, .018, 1))
    z = n('TexNoise', Scale=5., Detail=9., Roughness=.65)
    n.u(g, z, 3, 0)
    h = n('Value')
    h.name = 'hollin'
    h.outputs[0].default_value = 0
    r = n('MapRange')
    n.u(z, r)
    r.inputs[1].default_value, r.inputs[2].default_value = .40, .62
    ho = n.mate('MULTIPLY', r.outputs[0], h.outputs[0])
    col = n.color(ho, col, (.018, .015, .013, 1))
    b = n('BsdfPrincipled', Roughness=.36)
    b.inputs['Coat Weight'].default_value = .25
    b.inputs['Coat Roughness'].default_value = .15
    b.inputs['Subsurface Weight'].default_value = .06
    b.inputs['Subsurface Radius'].default_value = (.02, .01, .004)
    n.t.links.new(col, b.inputs['Base Color'])
    f = n('TexNoise', Scale=260., Detail=3.)
    n.u(g, f, 3, 0)
    bu = n('Bump', Strength=.12, Distance=.0006)
    n.u(f, bu, 0, 'Height')
    n.u(bu, b, 0, 'Normal')
    n.u(b, n.out)
    return n.m


class Muneco:
    """mira hacia -Y. h: huesos (vacios). Los brazos y piernas cuelgan en -Z"""

    def __init__(self, p=(0, 0, 0), botas=True, tatuaje=False, nombre='m', base=(.93, .52, .035)):
        self.h, self.botas, self.pies = {}, {}, {}
        pl, pe = mat_plastico('pl', None, False, base), mat_plastico('pecho', (0, .33, .062), False, base)
        ca = mat_plastico('cabeza', (0, .195, .032), False, base)
        an = mat_plastico('antebrazo', None, .0 if tatuaje is True else tatuaje, base) if tatuaje is not False else pl
        self.mats = [pl, pe, ca, an]
        go = plano('goma', (.028, .029, .032), .55)
        ac = plano('acero', (.55, .56, .58), .28, 1.)
        H = self.h
        H['raiz'] = vacio(nombre, p)
        H['pelvis'] = vacio('pelvis', (0, 0, .93), H['raiz'])
        perfil('pelvis', [(-.10, .02, .02), (-.095, .09, .07), (-.03, .155, .105), (.05, .155, .10), (.10, .135, .09), (.115, .05, .04)], pl, H['pelvis'])
        perfil('cintura', [(.06, .11, .075), (.10, .115, .08), (.14, .108, .075), (.18, .118, .082), (.22, .11, .078), (.26, .12, .08)], go, H['pelvis'], e=2.1, anillos=70)
        H['torso'] = vacio('torso', (0, 0, .17), H['pelvis'])
        perfil('torso', [(.03, .06, .05), (.035, .125, .085), (.10, .150, .105), (.22, .178, .122, 0, -.005), (.33, .185, .118, 0, -.004), (.385, .150, .09), (.415, .07, .06), (.42, .02, .02)], pe, H['torso'], 72, 80, 2.5)
        H['cuello'] = vacio('cuello', (0, .005, .405), H['torso'])
        perfil('cuello', [(-.01, .058, .058), (.012, .056, .056), (.022, .048, .048), (.034, .056, .056), (.046, .048, .048), (.058, .055, .055), (.07, .048, .048), (.10, .046, .046)], go, H['cuello'], e=2, anillos=80)
        H['cabeza'] = vacio('cabeza', (0, 0, .085), H['cuello'])
        perfil('cabeza', [(-.012, .02, .02, 0, -.02), (-.008, .044, .052, 0, -.022), (.035, .062, .080, 0, -.016), (.09, .073, .092, 0, -.008), (.15, .079, .100), (.20, .076, .097, 0, .003), (.238, .058, .076, 0, .005), (.256, .026, .034, 0, .006), (.259, .004, .004, 0, .006)], ca, H['cabeza'], 72, 80, 2.15)
        perfil('nariz', [(.082, .004, .004, 0, -.098), (.086, .013, .017, 0, -.099), (.105, .011, .013, 0, -.098), (.135, .006, .007, 0, -.098), (.142, .001, .001, 0, -.095)], ca, H['cabeza'], 24, 24, 2)
        for s in (-1, 1):       # cuencas, tornillos y costura de la cabeza
            bola('ojo', .0165, go, H['cabeza'], (s * .030, -.0905, .137), (1.15, .45, .8), 20)
            bola('oreja', .021, ac, H['cabeza'], (s * .078, .004, .125), (.35, 1, 1), 20)
        perfil('boca', [(-.027, .001, .001), (-.025, .003, .004), (.025, .003, .004), (.027, .001, .001)], go, H['cabeza'], 16, 16, 2)
        b = bpy.data.objects[[o.name for o in H['cabeza'].children if o.name.startswith('boca')][-1]]
        b.rotation_euler[1], b.location = math.pi / 2, (0, -.0965, .052)
        for s, l in ((1, 'i'), (-1, 'd')):
            H['hombro' + l] = vacio('hombro', (s * .212, 0, .345), H['torso'])
            bola('hombro', .058, go, H['hombro' + l])
            bola('perno', .02, ac, H['hombro' + l], (s * .054, 0, 0), (.45, 1, 1), 20)
            perfil('brazo', [(-.035, .02, .02), (-.04, .044, .047), (-.09, .050, .054), (-.18, .044, .047), (-.245, .038, .040), (-.258, .02, .02)], pl, H['hombro' + l])
            H['codo' + l] = vacio('codo', (0, 0, -.285), H['hombro' + l])
            bola('codo', .037, go, H['codo' + l])
            perfil('antebrazo', [(-.022, .015, .015), (-.026, .035, .037), (-.075, .043, .045), (-.16, .035, .037), (-.225, .027, .027), (-.235, .012, .012)], an, H['codo' + l], 64, 60)
            H['mano' + l] = vacio('mano', (0, 0, -.25), H['codo' + l])
            bola('muneca', .024, go, H['mano' + l])
            perfil('palma', [(-.012, .01, .012), (-.016, .017, .030), (-.06, .018, .043), (-.095, .016, .043), (-.102, .008, .03)], pl, H['mano' + l], e=2.6)
            H['dedos' + l] = []
            for i in range(4):
                d1 = vacio('dedo', (0, (i - 1.5) * .0215, -.098), H['mano' + l])
                L = (.036, .041, .038, .031)[i]
                perfil('f1', [(.004, .004, .004), (0, .0098, .0098), (-L, .0092, .0092), (-L - .006, .003, .003)], pl, d1, 16, 16, 2)
                d2 = vacio('dedo2', (0, 0, -L - .004), d1)
                perfil('f2', [(.003, .004, .004), (0, .0094, .0094), (-L * .95, .0080, .0080), (-L * .95 - .008, .002, .002)], pl, d2, 16, 16, 2)
                H['dedos' + l] += [d1, d2]
            t = vacio('pulgar', (0, -.036, -.032), H['mano' + l])
            t.rotation_euler = (math.radians(-38), 0, 0)
            perfil('p1', [(.004, .004, .004), (0, .0115, .0115), (-.062, .0098, .0098), (-.071, .003, .003)], pl, t, 16, 16, 2)
            H['pulgar' + l] = t
            H['cadera' + l] = vacio('cadera', (s * .092, 0, -.045), H['pelvis'])
            bola('cadera', .066, go, H['cadera' + l])
            perfil('muslo', [(-.03, .03, .03), (-.04, .070, .078), (-.12, .075, .084), (-.27, .061, .066), (-.375, .049, .053), (-.39, .02, .02)], pl, H['cadera' + l])
            H['rodilla' + l] = vacio('rodilla', (0, 0, -.42), H['cadera' + l])
            bola('rodilla', .048, go, H['rodilla' + l])
            perfil('pierna', [(-.03, .02, .02), (-.035, .044, .047), (-.10, .043, .050, 0, .006), (-.25, .034, .038, 0, .003), (-.345, .029, .032), (-.36, .015, .015)], pl, H['rodilla' + l])
            H['tobillo' + l] = vacio('tobillo', (0, 0, -.385), H['rodilla' + l])
            bola('tobillo', .034, go, H['tobillo' + l])
            pie = perfil('pie', [(.085, .012, .012), (.08, .030, .032), (.03, .038, .036), (-.06, .047, .033), (-.12, .046, .026), (-.158, .028, .016), (-.165, .008, .006)], pl, H['tobillo' + l], e=2.5)
            pie.rotation_euler = (math.radians(-90), 0, 0)
            pie.location = (0, 0, -.045)
            pie.rotation_euler = (math.radians(-90), 0, 0)
            self.pies[l] = pie
        # el pie se construyo a lo largo de Z: z- es la punta -> hacia -Y
        for q in self.pies.values():
            q.rotation_euler = (math.radians(-90), 0, 0)
        if botas:
            with bpy.data.libraries.load(str(T/'rubber_boots'/'rubber_boots.blend')) as (a, b):
                b.objects = ['rubber_boots_l_LOD0', 'rubber_boots_r_LOD0']
            for o, l, s in zip(b.objects, 'id', (1, -1)):
                bpy.context.scene.collection.objects.link(o)
                o.parent = H['tobillo' + l]
                o.location = (0, -.088, -.08)
                o.scale = (1.34, 1.30, .86)
                o.data.materials.clear()
                o.data.materials.append(plano('hule', (.62, .022, .016), .22, 0, .5))
                self.botas[l] = o
                self.pies[l].hide_render = True

    def r(self, hueso, x=0, y=0, z=0):
        self.h[hueso].rotation_euler = [math.radians(v) for v in (x, y, z)]

    def puno(self, l, k=1., pulgar=0):
        """k: 0 abierta, 1 cerrada (hacia dentro)"""
        s = -1 if l == 'i' else 1
        for i, d in enumerate(self.h['dedos' + l]):
            d.rotation_euler[1] = -s * math.radians((78 if i % 2 == 0 else 95) * k)
        self.h['pulgar' + l].rotation_euler = (math.radians(-38 - 30 * pulgar), -s * math.radians(35 * k * (1 - pulgar)), 0)

    def valor(self, nombre, v):
        for m in set(self.mats):
            n = m.node_tree.nodes.get(nombre)
            if n:
                n.outputs[0].default_value = v
                n.outputs[0].keyframe_insert('default_value')

    def clave(self):
        for o in self.h.values():
            for q in o if isinstance(o, list) else [o]:
                q.keyframe_insert('rotation_euler')
                q.keyframe_insert('location')


# ------------------------------------------------------------------ rayo
def quebrada(p0, p1, g, rug=.20, niveles=9):
    p = np.array([p0, p1], float)
    d = np.linalg.norm(p[1] - p[0]) * rug
    for _ in range(niveles):
        m = (p[1:] + p[:-1]) / 2 + g.normal(size=(len(p) - 1, 3)) * d * .33
        q = np.empty((len(p) * 2 - 1, 3))
        q[::2], q[1::2] = p, m
        p, d = q, d * .60
    return p


def tubos(curvas, lados=7):
    V, C, b = [], [], 0
    for p, r in curvas:
        t = np.gradient(p, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
        u = np.cross(t, [.31, .52, .79])
        u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
        w = np.cross(t, u)
        a = np.linspace(0, 2 * math.pi, lados + 1)[None, :, None]
        V.append((p[:, None] + (u[:, None] * np.cos(a) + w[:, None] * np.sin(a)) * np.asarray(r)[:, None, None]).reshape(-1, 3))
        C.append(rej(lados + 1, len(p)) + b)
        b += len(V[-1])
    return np.concatenate(V), np.concatenate(C)


class Rayo:
    """rayo ramificado con su propia luz; intensidad(k) lo enciende y apaga"""

    def __init__(self, p0, p1, semilla=1, grueso=.02, ramas=9, luz_w=2500, fuerza=90, ruta=.16):
        g = np.random.default_rng(semilla)
        t = quebrada(p0, p1, g, ruta)
        cu = [(t, np.linspace(grueso * 1.5, grueso, len(t)))]
        L = np.linalg.norm(np.array(p1, float) - p0)
        for _ in range(ramas):
            i = int(g.uniform(.05, .72) * len(t))
            d = np.array(p1, float) - p0
            d = d / L + g.normal(size=3) * np.array([.75, .3, .25])
            q = quebrada(t[i], t[i] + d / np.linalg.norm(d) * L * g.uniform(.10, .30), g, .24, 7)
            cu.append((q, np.linspace(grueso * .5, grueso * .05, len(q))))
            j = int(g.uniform(.3, .7) * len(q))
            q2 = quebrada(q[j], q[j] + (d + g.normal(size=3) * .6) * L * .08, g, .24, 5)
            cu.append((q2, np.linspace(grueso * .22, grueso * .03, len(q2))))
        v, c = tubos(cu)
        n = N('rayo')
        self.e = n('Emission', Color=(.62, .74, 1, 1), Strength=fuerza)
        n.u(self.e, n.out)
        self.o = malla('rayo', v, c, n.m)
        self.o.visible_diffuse = self.o.visible_glossy = False
        self.f, self.w = fuerza, luz_w
        self.l = []
        for k in (.35, .7, .93):
            q = Vector(t[int(k * (len(t) - 1))])
            self.l.append(foco('luzrayo', 'POINT', q, q + Vector((0, 0, -1)), 0, .15, (.68, .78, 1)))
        self.k(0)

    def k(self, k, graba=False):
        self.o.scale = (1, 1, 1) if k > .02 else (0, 0, 0)
        self.e.inputs[1].default_value = self.f * k
        for l in self.l:
            l.data.energy = self.w * k
        self.o.hide_render = k <= .02


def cartas(n, semilla=1, color=(.9, .92, .95), brillo=0.):
    """nubes de vapor/humo: planos con transparencia que miran a la camara"""
    f = A/'nube.png'
    if not f.exists():
        g = np.random.default_rng(0)
        q = np.fft.fftfreq(512)
        k = np.sqrt(q[:, None] ** 2 + q[None] ** 2) + 1 / 512
        z = np.fft.ifft2(np.fft.fft2(g.normal(size=(512, 512))) / k ** 1.75).real
        z = (z - z.min()) / (z.max() - z.min())
        y, x = np.mgrid[-1:1:512j, -1:1:512j]
        a = np.clip((1 - np.sqrt(x * x + y * y)) * 1.7, 0, 1) ** 1.3 * np.clip((z - .28) * 2.1, 0, 1)
        im = bpy.data.images.new('nube', 512, 512)
        im.pixels.foreach_set(np.repeat(a[..., None], 4, 2).astype(np.float32).ravel())
        im.filepath_raw, im.file_format = str(f), 'PNG'
        im.save()
    out = []
    for i in range(n):
        m = N('humo')
        t = m('TexImage', image=imagen(f, True), extension='CLIP')
        d, tl, ad = m('BsdfDiffuse', Color=(*color, 1)), m('BsdfTranslucent', Color=(*color, 1)), m('MixShader')
        m.u(d, ad, 0, 1)
        m.u(tl, ad, 0, 2)
        tr, mx = m('BsdfTransparent'), m('MixShader')
        op = m('Value')
        op.name = 'op'
        fa = m.mate('MULTIPLY', t.outputs[0], op.outputs[0])
        m.t.links.new(fa, mx.inputs[0])
        m.u(tr, mx, 0, 1)
        m.u(ad, mx, 0, 2)
        m.u(mx, m.out)
        o = malla('humo', [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], m.m, [(0, 0), (1, 0), (1, 1), (0, 1)], None, False)
        o.visible_shadow = False
        out.append(o)
    return out


def carta(o, p, tam, op, giro, cam):
    o.location = p
    o.rotation_mode = 'QUATERNION'
    q = (Vector(cam) - Vector(p)).to_track_quat('Z', 'Y')
    o.rotation_quaternion = q @ Euler((0, 0, giro)).to_quaternion()
    o.scale = (max(tam, 1e-4),) * 3
    n = o.data.materials[0].node_tree.nodes['op']
    n.outputs[0].default_value = max(op, 0)
    for d in ('location', 'rotation_quaternion', 'scale'):
        o.keyframe_insert(d)
    n.outputs[0].keyframe_insert('default_value')


# ------------------------------------------------------------------ objetos
def torno(nombre, pf, mat, padre=None, seg=64):
    a = np.linspace(0, 2 * math.pi, seg + 1)
    p = np.array(pf, float)
    v = np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:2], seg + 1, 1)], -1)
    return malla(nombre, v.reshape(-1, 3), rej(seg + 1, len(p)), mat, None, padre)


def palo_golf(padre):
    ac = plano('cromo', (.75, .76, .78), .16, 1.)
    v = vacio('palo', (0, 0, 0), padre)
    torno('varilla', [(.0001, -.12), (.006, -.12), (.0045, .80), (.0001, .80)], ac, v, 24)
    torno('grip', [(.0001, -.17), (.012, -.17), (.0125, -.16), (.0095, .10), (.0001, .10)], plano('grip', (.02, .02, .022), .7), v, 24)
    c = perfil('cabeza_palo', [(0, .008, .010), (.02, .012, .018), (.06, .010, .026), (.088, .007, .028), (.095, .002, .012)], ac, v, 32, 24, 2.8)
    c.rotation_euler, c.location = (math.radians(68), 0, 0), (0, .012, .79)
    return v


def trofeo(padre, texto='#1'):
    oro = plano('oro', (1., .60, .16), .16, 1.)
    v = vacio('trofeo', (0, 0, 0), padre)
    torno('copa', [(.0001, 0), (.016, 0), (.014, .03), (.022, .045), (.014, .06), (.02, .075), (.05, .10), (.066, .14), (.070, .19), (.074, .20), (.068, .20), (.062, .15), (.04, .105), (.0001, .09)], oro, v)
    torno('base', [(.0001, -.07), (.052, -.07), (.054, -.062), (.050, -.012), (.03, -.008), (.0001, 0)], plano('madera', (.03, .012, .006), .3, 0, .6), v)
    for s in (-1, 1):
        a = np.linspace(-1.35, 1.5, 24)
        p = np.c_[s * (.062 + .036 * np.cos(a)), 0 * a, .148 + .036 * np.sin(a)]
        q, c = tubos([(p, np.full(24, .0052))], 12)
        malla('asa', q, c, oro, None, v)
    return v


def sombrero(padre):
    f = plano('fieltro', (.26, .155, .07), .95)
    v = vacio('sombrero', (0, .004, .185), padre)
    torno('ala', [(.080, 0), (.085, .002), (.165, .010), (.180, .013), (.181, .017), (.165, .015), (.088, .010), (.084, .02)], f, v, 96)
    o = torno('copa_s', [(.087, .003), (.088, .03), (.082, .07), (.062, .11), (.035, .132), (.012, .136), (.0001, .135)], f, v, 96)
    w = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get('co', w)
    w = w.reshape(-1, 3)
    a = np.arctan2(w[:, 1], w[:, 0])        # los cuatro pellizcos del sombrero de guardabosques
    w[:, :2] *= (1 - np.clip(w[:, 2] / .13, 0, 1)[:, None] ** 1.4 * .34 * np.cos(2 * a - 1.57)[:, None] ** 2)
    o.data.vertices.foreach_set('co', w.ravel())
    torno('cinta', [(.0895, .008), (.0905, .010), (.0905, .026), (.089, .028)], plano('cuero', (.05, .02, .01), .45), v, 96)
    for o in v.children:
        o.scale = (1, 1.2, 1)
    return v


def texto3d(s, tam, mat, p, rot, padre=None, fondo=.004):
    c = bpy.data.curves.new('t', 'FONT')
    c.body, c.size, c.align_x, c.align_y, c.extrude = s, tam, 'CENTER', 'CENTER', fondo
    c.font = bpy.data.fonts.load(str(A.parent/'mont.ttf'))
    c.materials.append(mat)
    o = bpy.data.objects.new('t', c)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler, o.parent = p, rot, padre
    return o


def caseta(p=(0, 0, 0), giro=0.):
    """caseta de guarda: tablas, tejado, puerta abierta y ventana"""
    v = vacio('caseta', p)
    v.rotation_euler[2] = giro
    md, cl, os = pbr('weathered_brown_planks', 1.6, (.95, .66, .42), math.pi / 2), pbr('weathered_brown_planks', 1.1, (.30, .20, .13)), plano('interior', (.30, .19, .10), .8)
    W, D, Hh = 2.3, 2.0, 2.25
    g = np.random.default_rng(3)
    def pared(x0, x1, z0, z1, cara):
        x = x0
        while x < x1 - .01:
            w = min(.145, x1 - x)
            e = g.uniform(-.004, .004)
            if cara == 'f':
                caja('tabla', (w - .006, .03, z1 - z0), md, (x + w / 2, -D / 2 + e, (z0 + z1) / 2), v, .004)
            elif cara == 't':
                caja('tabla', (w - .006, .03, z1 - z0), md, (x + w / 2, D / 2 + e, (z0 + z1) / 2), v, .004)
            else:
                s = -1 if cara == 'l' else 1
                caja('tabla', (.03, w - .006, z1 - z0), md, (s * W / 2 + e, x + w / 2, (z0 + z1) / 2), v, .004)
            x += w
    # frente: puerta (-.95..-.15) y ventana (.15..0.95, 1.0..1.75)
    pared(-W / 2, -.98, 0, Hh, 'f'), pared(-.98, -.12, 2.02, Hh, 'f'), pared(-.12, .16, 0, Hh, 'f')
    pared(.16, .98, 0, 1.14, 'f'), pared(.16, .98, 2.02, Hh, 'f'), pared(.98, W / 2, 0, Hh, 'f')
    for c in 'lr':
        pared(-D / 2, D / 2, 0, Hh, c)
    pared(-W / 2, W / 2, 0, Hh, 't')
    caja('fondo', (W - .08, .02, Hh), os, (0, D / 2 - .04, Hh / 2), v, 0)
    caja('piso', (W, D, .10), cl, (0, 0, .05), v)
    caja('escalon', (1.0, .35, .08), cl, (-.55, -D / 2 - .18, .04), v)
    for x, w, z, h in ((-.98, .07, 1.01, 2.02), (-.12, .07, 1.01, 2.02), (.16, .06, 1.58, .92), (.98, .06, 1.58, .92)):
        caja('marco', (w, .07, h), cl, (x, -D / 2 - .01, z), v)
    for x, w, z in ((-.55, .95, 2.04), (.57, .92, 2.04), (.57, .98, 1.12)):
        caja('marco', (w, .08, .07), cl, (x, -D / 2 - .015, z), v)
    for s in (-1, 1):
        o = caja('tejado', (W / 2 + .42, D + .7, .06), cl, (s * .68, 0, Hh + .30), v)
        o.rotation_euler[1] = s * math.radians(24)
    malla('pinon', [(-W / 2, -D / 2, Hh), (W / 2, -D / 2, Hh), (0, -D / 2, Hh + .54), (0, -D / 2, Hh + .54)], [(0, 1, 2, 3)], md, None, v, False)
    caja('letrero', (1.15, .035, .27), cl, (0, -D / 2 - .05, Hh + .12), v)
    texto3d('RANGER', .19, plano('letras', (.85, .78, .55), .6), (0, -D / 2 - .072, Hh + .12), (math.pi / 2, 0, 0), v)
    return v

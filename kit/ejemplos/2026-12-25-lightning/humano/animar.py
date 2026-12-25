"""Video del rayo con el hombre. Uso: blender -b --factory-startup -P animar.py -- salida escala muestras planos|todos [paso]"""
import importlib.util, json, sys, time, traceback
sys.path.insert(0, r'trabajo/humano')
from humano import *  # noqa
_s = importlib.util.spec_from_file_location('Zrayo', str(A/'animar.py'))
Z = importlib.util.module_from_spec(_s)
_s.loader.exec_module(Z)
FPS, PAL, w, DUR, PLANOS, IN, FI = Z.FPS, Z.PAL, Z.w, Z.DUR, Z.PLANOS, Z.IN, Z.FI
s01, frena, rebote, chispa, mez, tiembla, Humo, luces, casa = Z.s01, Z.frena, Z.rebote, Z.chispa, Z.mez, Z.tiembla, Z.Humo, Z.luces, Z.casa

FELIZ = dict(mouthSmile=.75, browOuterUp=.3, cheekSquint=.35, mouthUpperUp=.15)
SUSTO = dict(eyeWide=1., browInnerUp=1., browOuterUp=.8, jawOpen=.30, mouthStretch=.55, mouthFrown=.35, mouthLowerDown=.3)
APRIETA = dict(eyeSquint=.8, cheekSquint=.7, browDown=.8, mouthStretch=.9, mouthLowerDown=.8, mouthUpperUp=.6, noseSneer=.6)
GRITO = dict(eyeWide=.9, browInnerUp=.9, browOuterUp=.6, jawOpen=.75, mouthStretch=.4, mouthLowerDown=.4, mouthUpperUp=.3)
ATONTADO = dict(eyeWide=.35, browInnerUp=.7, mouthSmile=.45, mouthPress=.3, browOuterUpLeft=.6)


def gesto(m, *partes, ojos=0.):
    """mezcla de gestos (gesto, cantidad)"""
    k = {}
    for g, q in partes:
        for n, v in g.items():
            k[n] = k.get(n, 0) + v * q
    k['eyeBlink'] = max(k.get('eyeBlink', 0), ojos)
    m.cara(**k)


def parpadea(t, cada=2.3, fase=.7):
    x = (t + fase) % cada
    return max(0, 1 - abs(x - .09) / .08)


def jit(v, q, k=.01):
    return tuple(a + b * k for a, b in zip(v, q))


def parado(m, abre=5):
    for l in 'LR':
        m.pierna(l, 1, 2, abre)


def relajado(m, l, q=(0, 0, 0), abre=.30):
    s = 1 if l == 'L' else -1
    m.apunta([f'upperarm01.{l}', f'upperarm02.{l}'], jit((s * abre, .02, -.95), q))
    m.antebrazo(l, jit((s * (abre - .16), -.25, -.95), q), (-s * .25, -1, 0))
    m.mano(l, .30)


def club(m):
    v = vacio('club')
    v.rotation_mode = 'QUATERNION'
    palo_golf(v)
    return v


def empuna(m, v):
    c, lat = m.en_puno('R')
    v.location, v.rotation_quaternion = c, lat.to_track_quat('Z', 'Y')


CAM1 = ((.38, -3.40, .80), (-.10, 0, 1.30))


def pose_golf(m, t, alza=1., q=(0, 0, 0)):
    parado(m)
    z = 1.2 * math.sin(t * 2)
    m.apunta(['upperarm01.R', 'upperarm02.R'], jit(mez((-.35, -.1, -.9), (-.75, -.35, .35 + .01 * z), alza), q))
    m.antebrazo('R', jit(mez((-.1, -.8, -.4), (-.10, -.62, .70), alza), q), (0, .7, .75))
    m.mano('R', 1.)


def cadera(m, q=(0, 0, 0)):
    m.apunta(['upperarm01.L', 'upperarm02.L'], jit((.62, .30, -.80), q))
    m.antebrazo('L', (-.62, -.42, -.55), (-.2, -.5, .8))
    m.mano('L', .45)


def p1():
    ci = campo(1.15, 150)
    m = Hombre(erizo=(0., 1.))
    v = club(m)
    m.ve_pelo(0.)
    pose_golf(m, 0), cadera(m), m.cabeza(-6, 0, 6), m.espalda(-4), m.aplica()
    empuna(m, v)
    bpy.context.view_layer.update()
    top = v.matrix_world @ Vector((0, .05, .86))
    R = [Rayo((x, 5, 17), top, s, .011, 14, 1300, 110, .17) for x, s in ((.9, 4), (0, 9))]
    luces(150, 300)
    c = camara(*CAM1, 35, 2.8, (0, -.1, 1.5))
    t0 = w(1, 'hits')

    def pose(t):
        k = chispa(t, t0, .85)
        R[0].k(k if int(t * 15) % 3 else 0), R[1].k(0 if int(t * 15) % 3 else k)
        ci.default_value = 1.15 + 2. * k + .9 * chispa(t, .25, .35)
        q = tiembla(t, 6 if t >= t0 else 0)
        pose_golf(m, t, 1, q)
        h = rebote(t, t0, .3)
        if h == 0:
            cadera(m)
            gesto(m, (FELIZ, 1), ojos=parpadea(t, 2.3, 1.9))
        else:
            m.apunta(['upperarm01.L', 'upperarm02.L'], jit(mez((.62, .30, -.80), (.95, -.1, .15), h), q))
            m.antebrazo('L', jit(mez((-.62, -.42, -.55), (.80, -.35, .45), h), q), (0, -.3, 1))
            m.mano('L', .02, 8)
            gesto(m, (APRIETA, .35), (GRITO, .9))
        m.cabeza(-6 + 1.5 * q[0], q[1], 6 * (1 - h) + 1.5 * q[2]), m.espalda(-4 + q[1] * .7, q[2] * .7, q[0] * .7)
        m.ve_pelo(1. if t >= t0 + .02 else 0.)
        m.ensucia(.85 * s01(t, t0, t0 + .7), .40 * s01(t, t0, t0 + .7))
        m.aplica()
        empuna(m, v)
        a = s01(t, .2, t0)
        z = tiembla(t, .012 * k)
        mueve(c, Vector(mez(CAM1[0], (.28, -2.80, .85), a)) + Vector(z), mez(CAM1[1], (-.06, 0, 1.48), a), (0, -.1, 1.5))
    return pose, [m, v]


def p2a():
    campo(1.15, 60)
    m = Hombre(erizo=1.)
    m.ensucia(.85, .42)
    v = vacio('copa')
    tr = trofeo(v)
    tr.location = (0, 0, .02)
    luces(170, 280, -1)
    foco('relleno', 'AREA', (-2.5, -3, 1.2), (0, 0, 1.2), 35, 2., (.8, .88, 1))
    c = camara((-.2, -1.9, 1.5), (.08, 0, 1.55), 45, 3.2, (0, -.17, 1.68))
    h = Humo(12, [lambda: m.pto('head', True) + Vector((0, .02, .08))], (.10, .10, .11), .12, .5, 1.5, 3, 1.3, .05)
    g = np.random.default_rng(2)
    cols = [plano('conf%d' % i, q, .4) for i, q in enumerate(((.9, .03, .05), (.02, .25, .9), (.95, .6, .02), (.02, .6, .15), (.8, .1, .6), (.9, .9, .9)))]
    conf = []
    for i in range(170):
        o = malla('conf', np.array([(-1, -.6, 0), (1, -.6, 0), (1, .6, 0), (-1, .6, 0)]) * .017, [(0, 1, 2, 3)], cols[i % 6], None, None, False)
        conf.append((o, g.uniform(-.85, .85), g.uniform(-.75, .7), g.uniform(1.8, 4.1), g.uniform(.8, 1.3), g.uniform(-9, 9, 3), g.uniform(0, 6, 3)))
    a0 = IN['2a']

    def pose(t):
        k = rebote(t, a0 + .12, .5)
        parado(m)
        m.apunta(['upperarm01.L', 'upperarm02.L'], mez((.35, -.2, -.9), (.36, -.55, -.35), k))
        m.antebrazo('L', mez((.1, -.8, -.4), (.10, -.30, .95), k), (.3, .8, .5))
        m.mano('L', .85)
        relajado(m, 'R')
        m.cabeza(2, 6 * math.sin(t * 2.2), -6 + 24 * s01(t, a0 + .75, a0 + 1.15)), m.espalda(0, 2 * math.sin(t * 2))
        gesto(m, (SUSTO, 1 - s01(t, a0 + .55, a0 + .95)), (ATONTADO, s01(t, a0 + .55, a0 + .95)), ojos=max(parpadea(t, 9, -a0 - .60), parpadea(t, 9, -a0 - .85)))
        m.aplica()
        q, _ = m.en_puno('L')
        v.location = q
        for o, x, y, z, ve, gi, f in conf:
            r = t - a0
            o.location = (x + .06 * math.sin(3 * r + f[0]), y, z - ve * r)
            o.rotation_euler = gi * r + f
        cam = (-.22 + .12 * (t - a0), -1.95 + .08 * (t - a0), 1.52)
        h.pon(t + 2, a0, cam)
        mueve(c, cam, (.10, 0, 1.58), (0, -.17, 1.68))
    return pose, [m, v] + [x[0] for x in conf]


def fundir(m, quita=()):
    """malla unica ya posada (cuerpo, ropa, botas) + el pelo aparte"""
    dep = bpy.context.evaluated_depsgraph_get()
    obs = []
    for o in [x for k, x in m.d.items() if x.type == 'MESH' and k not in quita] + [x[0] for x in m.pegados if x[0].type == 'MESH']:
        e = o.evaluated_get(dep)
        me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dep)
        n = bpy.data.objects.new('f', me)
        bpy.context.scene.collection.objects.link(n)
        n.matrix_world = o.matrix_world
        obs.append(n)
    bpy.ops.object.select_all(action='DESELECT')
    for n in obs:
        if n.data.uv_layers:
            n.data.uv_layers.active_index = 0
            n.data.uv_layers[0].name = 'UVMap'
        n.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    r = bpy.context.view_layer.objects.active
    pl = [x[0] for x in m.pegados if x[0].type == 'CURVES'][0]
    M = pl.matrix_world.copy()
    for o in list(m.d.values()) + [x[0] for x in m.pegados if x[0].type == 'MESH']:
        bpy.data.objects.remove(o)
    return r.data, pl, M


TONOS = [1., 1.18, 1.36, .62, .80, .45, 1.62]


def p2b():
    ci = campo(1.2, 60, 2)
    m = Hombre(hebras=9000)
    for x in m.b.modifiers:
        if x.type == 'SUBSURF':
            x.show_viewport = x.show_render = False
    parado(m), relajado(m, 'L'), relajado(m, 'R'), m.cara(), m.aplica()
    cu, pl, M = fundir(m, ('teeth_base', 'tongue01'))
    for o in [o for o in bpy.data.objects if o.data == cu]:
        bpy.data.objects.remove(o)  # el molde se quedaba en escena, sin pelo
    pl.data.attributes['radius'].data.foreach_set('value', np.full(len(pl.data.points), .00028, np.float32))
    g = np.random.default_rng(1)
    n = 0
    for i in range(100):
        for j in range(150):
            q = Matrix.Translation(((i - 49.5) * .95 + g.uniform(-.1, .1), j * .95 + g.uniform(-.1, .1), 0)) @ Matrix.Rotation(g.uniform(-.3, .3), 4, 'Z') @ Matrix.Diagonal((1, 1, g.uniform(.95, 1.04), 1))
            o = bpy.data.objects.new('x', cu)
            o.matrix_world = q
            o.color = (TONOS[g.integers(len(TONOS))], g.uniform(.12, .75), g.uniform(.30, 1.0), 1)
            if (i, j) == (50, 0):
                o.color = (1, 1, 1, 1)  # el protagonista, camiseta amarilla
            bpy.context.scene.collection.objects.link(o)
            if j < 75:
                h = bpy.data.objects.new('p', pl.data)
                h.matrix_world = q @ M
                bpy.context.scene.collection.objects.link(h)
            n += 1
    bpy.data.objects.remove(pl)
    assert n == 15000
    X = (.475 + 3 * .95, 13 * .95, 1.85)
    R = [Rayo((X[0] + 2, X[1] + 4, 34), X, s, .028, 15, 7000, 110, .15) for s in (21, 33)]
    foco('sol', 'SUN', (-30, -40, 50), (0, 20, 0), 1.8, .3, (1, .9, .8))
    c = camara((0, -9, 6), (0, 16, 1), 38, 8)
    a0, t0 = IN['2b'], w(2, 'fifteen')

    def pose(t):
        k = chispa(t, t0, 1.0)
        R[0].k(k if int(t * 15) % 2 else 0), R[1].k(0 if int(t * 15) % 2 else k)
        ci.default_value = 1.2 + 1.6 * k
        a = frena(t, a0 - .1, FI['2b'], 2)
        mueve(c, mez((0, -3.5, 2.6), (0, -9, 8.5), a), mez((0, 12, 1.4), (1.2, 19, .9), a), (X[0], X[1], 1))
    return pose, []


def asador():
    ci = campo(.8, 60)
    m = Hombre()
    G = math.radians(52)
    m.rig.rotation_euler[2] = G
    fin = Vector((1.02, -.66, 1.40))
    fl = Matrix.Rotation(-G, 3, 'Z') @ fin
    ag = Vector((-.10, -.24, 1.07))
    d = (fl - ag).normalized()

    def agarra(q=(0, 0, 0)):
        for l in 'LR':
            m.pierna(l, 4, 6, 7)
        m.ik('R', ag + d * .04, (-.8, .3, -.6), d), m.ik('L', ag + d * .25, (.8, .3, -.6), d)
        m.mano('L', 1.), m.mano('R', 1.)
    agarra(), m.espalda(4), m.aplica()
    a, b = m.en_puno('R')[0], m.en_puno('L')[0]
    dw = (fin - (a + b) / 2).normalized()
    v, q = tubos([(np.array([a - dw * .16, a, b, fin]), np.array([.010, .009, .008, .005]))], 12)
    malla('vara', v, q, plano('vara', (.12, .06, .03), .8))
    M, kk = malvavisco(fin, dw)
    R = [Rayo((1.6, .5, 14), Vector((1.26, -.56, 0)), s, .014, 10, 150, 100, .07) for s in (51, 52, 57, 58)]
    luces(120, 200)
    return ci, m, agarra, fin, R, kk, M


def malvavisco(fin, d):
    n = N('malva')
    z, g = n('TexNoise', Scale=16., Detail=8.), n('TexCoord')
    n.u(g, z, 3, 0)
    kk = n('Value')
    fa = n.mate('SUBTRACT', n.mate('MULTIPLY', kk.outputs[0], 2.), z.outputs[0])
    r = n('ValToRGB')
    n.t.links.new(fa, r.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0, (.88, .84, .78, 1), 1, (.008, .006, .005, 1)
    for p_, c_ in ((.25, (.72, .42, .16, 1)), (.5, (.16, .05, .015, 1))):
        e.new(p_).color = c_
    bs = n('BsdfPrincipled', Roughness=.75)
    bs.inputs['Subsurface Weight'].default_value = .3
    bs.inputs['Subsurface Radius'].default_value = (.02, .015, .01)
    n.u(r, bs, 0, 'Base Color')
    bu = n('Bump', Strength=.35, Distance=.004)
    n.u(z, bu, 0, 'Height'), n.u(bu, bs, 0, 'Normal'), n.u(bs, n.out)
    M = perfil('malvavisco', [(-.055, .01, .01), (-.058, .036, .036), (-.045, .043, .043), (0, .045, .045), (.045, .043, .043), (.058, .036, .036), (.055, .01, .01)], n.m, None, 48, 60, 2)
    M.location, M.rotation_mode, M.rotation_quaternion = fin, 'QUATERNION', d.to_track_quat('Z', 'Y')
    return M, kk


def p3a():
    ci, m, agarra, fin, R, kk, M = asador()
    c = camara((.55, -4.2, 1.2), (.45, 0, 1.35), 35, 2.8, (.1, -.2, 1.5))
    a0 = IN['3a']

    def pose(t):
        Z.rayo_vivo(R, t, ci, .8)
        q = tiembla(t, .3)
        agarra()
        m.espalda(4 + q[0]), m.cabeza(4 + q[0], q[1], 6)
        gesto(m, (FELIZ, .9), ojos=parpadea(t, 1.9, -a0 + .4))
        m.aplica()
        kk.outputs[0].default_value = .22 * s01(t, a0, FI['3a'])
        a = s01(t, a0 - .5, FI['3a'] + .5)
        mueve(c, mez((.65, -4.1, 1.15), (.65, -3.2, 1.25), a), (.55, 0, 1.36), (.1, -.2, 1.5))
    return pose, [m]


def p3b():
    ci, m, agarra, fin, R, kk, M = asador()
    a0 = IN['3b']
    h = Humo(14, [fin + Vector((0, 0, .04))], (.12, .11, .11), .07, .35, .9, 5, 1.3, .03)
    c = camara((1.6, -1.35, 1.40), fin, 35, 3.2)

    def pose(t):
        Z.rayo_vivo(R, t, ci, .8)
        q = tiembla(t, .3)
        agarra()
        b = s01(t, w(3, 'hotter'), w(3, 'surface'))
        m.espalda(4), m.cabeza(6 + 5 * b + q[0], -7 * b, 6)
        gesto(m, (FELIZ, 1 - b), (dict(browInnerUp=1., eyeWide=.5, mouthFrown=.6, mouthPucker=.25, browOuterUp=.4), b), ojos=parpadea(t, 9, -w(3, 'the')))
        m.aplica()
        kk.outputs[0].default_value = .22 + .78 * s01(t, a0, w(3, 'surface'))
        s = 1 - .28 * s01(t, a0 + .2, w(3, 'Sun'))
        M.scale = (s, s, s * .95)
        cam = mez((1.66, -1.66, 1.42), (1.45, -1.27, 1.45), s01(t, a0, FI['3b']))
        h.pon(t, a0 + .15, cam)
        mueve(c, cam, fin + Vector((-.03, .0, .085)), fin + Vector((-.12, .06, 0)))
    return pose, [m, M]


class Corriente:
    def __init__(self, m, n=8, r=.0016, piernas=True):
        self.m, self.n, self.r, self.u, self.pi = m, n, r, -1, piernas
        self.mat = luz('arco', (.50, .66, 1), 16)
        self.o = malla('arcos', np.zeros((3, 3)), [(0, 1, 2)], self.mat)

    def pon(self, t, k=1.):
        i = int(t * 15)
        if i == self.u:
            return
        self.u = i
        g = np.random.default_rng(1000 + i)
        m, cu = self.m, []
        W = lambda h: np.array(m.pto(h))
        ru = [(('upperarm01.' + l, .062), ('lowerarm01.' + l, .050), ('wrist.' + l, .034)) for l in 'LR']
        if self.pi:
            ru += [(('upperleg01.' + l, .105), ('lowerleg01.' + l, .078), ('foot.' + l, .085)) for l in 'LR']
        for q in range(self.n):
            f = ru[q % len(ru)]
            pts, a0, gi = [], g.uniform(0, 6.28), g.normal() * 1.2
            for (h1, r1), (h2, r2) in zip(f, f[1:]):
                p, z = W(h1), W(h2)
                d = Vector(z - p).normalized()
                x = d.orthogonal().normalized()
                y, x = np.array(d.cross(x)), np.array(x)
                for s in np.linspace(0, 1, 26):
                    a = a0 + gi * len(pts) / 26 + g.normal() * .2
                    pts.append(p + (z - p) * s + (x * math.cos(a) + y * math.sin(a)) * (r1 + (r2 - r1) * s + abs(g.normal()) * .004))
            cu.append((np.array(pts), np.full(len(pts), self.r) * g.uniform(.5, 1.2)))
        ev = m.ropa.evaluated_get(bpy.context.evaluated_depsgraph_get())
        M, Mi = m.ropa.matrix_world, m.ropa.matrix_world.inverted()
        dd = (Mi.to_3x3() @ Vector((0, 1, 0))).normalized()
        for q in range(max(3, self.n - 2)):
            x, fx, pts, fr = g.uniform(-.15, .15), g.uniform(-.13, .13), [], g.uniform(8, 9)
            for s in np.linspace(0, 1, 46):
                xx, zz = x + (fx - x) * s + .022 * math.sin(s * fr + q) + g.normal() * .004, 1.49 - .50 * s
                o0 = m.rig.matrix_world @ Vector((xx, 0, zz + m.mueve_raiz.z))
                ok, pp, no, _ = ev.ray_cast(Mi @ (o0 + Vector((0, -1, 0))), dd, distance=1.3)
                if ok:
                    pts.append(np.array(M @ (pp + no * (.004 + abs(g.normal()) * .003))))
            if len(pts) > 8:
                pts = np.array(pts)
                cu.append((pts, np.full(len(pts), self.r) * g.uniform(.5, 1.5)))
                j = len(pts) // 2
                b = pts[j:j + 9]
                b = b + np.linspace(0, 1, len(b))[:, None] * np.array([g.choice((-1, 1)) * .06, -.004, .01]) + g.normal(size=b.shape) * .003
                cu.append((b, np.linspace(self.r * .7, self.r * .1, len(b))))
        v, c = tubos(cu, 6)
        v0 = self.o.data
        tmp = malla('tmp', v, c, self.mat)
        self.o.data = tmp.data
        bpy.data.objects.remove(tmp)
        bpy.data.meshes.remove(v0)
        self.mat.node_tree.nodes['Emission'].inputs[1].default_value = 16 * k * g.uniform(.6, 1.1)


def p4():
    ci = campo(.6, 150, 14)
    m = Hombre(erizo=.55)
    luces(55, 180)
    a0 = IN['4']
    k = Corriente(m)
    L = foco('arcos_luz', 'POINT', (.1, -.8, 1.4), (0, 0, 1.2), 14, .2, (.5, .65, 1))
    c = camara((.5, -1.5, 1.3), (0, 0, 1.3), 45, 3.2)

    def pose(t):
        q = tiembla(t, 2.5)
        parado(m, 8)
        for l, s in (('L', 1), ('R', -1)):
            m.apunta([f'upperarm01.{l}', f'upperarm02.{l}'], jit((s * .78, -.05, -.62), q))
            m.antebrazo(l, jit((s * .62, -.48, -.30), q), (s * .2, -.2, 1))
            m.mano(l, .12, 9)
        b = s01(t, a0 + .7, a0 + 1.3)
        m.cabeza(8 + q[0] * .7, q[1] * .7, -6 + 14 * b), m.espalda(q[2] * .6, q[0] * .6)
        gesto(m, (APRIETA, 1 - b), (SUSTO, b), ojos=.0)
        m.ensucia(.35, .18)
        m.aplica()
        k.pon(t)
        L.data.energy = 14 * (.4 + .6 * abs(math.sin(int(t * 15) * 2.1)))
        a = s01(t, a0 - .3, FI['4'] + .3)
        mueve(c, mez((.75, -2.0, 1.15), (-.30, -1.55, 1.55), a), mez((0, 0, 1.30), (0, 0, 1.52), a), (0, -.14, 1.5))
    return pose, [m]


def p5a():
    campo(1.05, 60, 14, [(0, 0, .5)])
    m = Hombre(hebras=3000)
    m.ensucia(.4, .2)
    luces(150, 380, -1)
    foco('vapor', 'AREA', (.3, 1.2, 1.0), (0, 0, .4), 60, .8, (.85, .92, 1))
    h = Humo(46, [lambda l=l: m.pto('foot.' + l) + Vector((0, -.01, .30)) for l in 'LR'], (.95, .97, 1.), .085, .40, .8, 7, 2.2, .06)
    c = camara((.45, -1.35, .42), (0, 0, .30), 50, 3.2, (0, -.1, .3))
    a0 = IN['5a']

    def pose(t):
        a = s01(t, w(5, 'sweat') - .2, w(5, 'steam'))
        q = tiembla(t, 1.2 * a)
        parado(m, 7)
        for i, l in enumerate('LR'):
            s = 1 if l == 'L' else -1
            m.D['foot.' + l] = ('abs', rot((0, 0, 1), s * 8 + q[1]) @ rot((1, 0, 0), q[i]) @ rot((0, 1, 0), q[2 - i]))
        relajado(m, 'L'), relajado(m, 'R')
        m.aplica()
        cam = mez((.46, -1.50, .50), (.32, -1.40, .44), s01(t, a0, FI['5a']))
        h.pon(t, w(5, 'sweat') - .25, cam, .35 + .65 * a)
        mueve(c, cam, (.03, 0, .34), (0, -.1, .3))
    return pose, [m]


def p5b():
    campo(1.15, 60, 26)
    m = Hombre(erizo=(0., .8))
    m.ensucia(.55, .28)
    luces(150, 320, -1)
    foco('relleno', 'AREA', (-2.5, -3, 1.2), (0, 0, 1.2), 35, 2., (.8, .88, 1))
    t0 = w(5, 'fly')
    parado(m, 6), relajado(m, 'L'), relajado(m, 'R'), m.aplica()
    B, O0 = m.botas, {}
    for l, o in B.items():
        O0[l] = o.matrix_world.copy()
        o.rotation_mode = 'QUATERNION'
    m.pegados = [x for x in m.pegados if x[0] not in B.values()]
    h = Humo(34, [(x, -.03, .22) for x in (-.13, .13)], (.95, .97, 1.), .15, .55, 1.0, 8, 2.2, .28)
    c = camara((.3, -3.15, .5), (0, 0, 1.2), 32, 3.2)

    def pose(t):
        q = max(0, t - t0)
        k = min(1, q * 20)
        salto = .20 * math.sin(math.pi * min(1, q / .45)) if q < .45 else 0
        ag = 0 if q == 0 else math.exp(-q * 3.6) * min(1, q * 15)
        z = tiembla(t, 1.6 if t < t0 else .4)
        for l, s in (('L', 1), ('R', -1)):
            v = (s * .30, -.28 if s > 0 else -.12, 4.8 if s > 0 else 4.35)
            C0 = Matrix.Translation((0, 0, .18))
            P = Matrix.Translation(Vector((v[0] * q, v[1] * q, v[2] * q - 2.3 * q * q)))
            G = Euler((s * 6.5 * q, 2.2 * q, s * 3 * q)).to_matrix().to_4x4()
            ce = O0[l].translation + Vector((0, 0, .17))
            B[l].matrix_world = P @ Matrix.Translation(ce) @ G @ Matrix.Translation(-ce) @ O0[l]
            m.pierna(l, 1 + 38 * ag, 2 + 62 * ag, 6 + 20 * ag, 24 * ag)
            ab = min(1, q * 7) * (ag * .75 + .25)
            m.apunta([f'upperarm01.{l}', f'upperarm02.{l}'], jit(mez((s * .30, .02, -.95), (s * .95, -.15, .25), ab), z))
            m.antebrazo(l, jit(mez((s * .14, -.25, -.95), (s * .65, -.35, .70), ab), z), mez((-s * .25, -1, 0), (0, -.4, 1), ab))
            m.mano(l, .3 - .28 * ab, 8 * ab)
        m.cabeza(-34 * s01(t, t0 + .08, t0 + .35) + 40 * s01(t, FI['5b'] - .28, FI['5b'] - .04)), m.espalda(-7 * ab)
        if q == 0:
            gesto(m, (APRIETA, .9))
        else:
            gesto(m, (GRITO, .85), (SUSTO, .15))
        m.ve_pelo(.8 if q > 0 else 0.)
        m.mueve_raiz = Vector((0, 0, salto))
        m.aplica()
        cam = (.32, -3.25, .45)
        h.pon(t, t0 - .02, cam, k * max(0, 1 - q / 1.0))
        mueve(c, cam, mez((0, 0, .98), (0, 0, 1.50), frena(t, t0, t0 + .5)), (0, 0, 1.2))
    return pose, [m] + list(B.values())


def p6():
    campo(1.05, 150, 20)
    m = Hombre(erizo=.8)
    m.ensucia(.55, .12)
    luces(130, 280)
    foco('piel', 'AREA', (-.4, -1.7, 1.9), (.12, -.35, 1.4), 20, .6, (1, .94, .88))
    a0 = IN['6']
    c = camara((.1, -1.5, 1.5), (.1, 0, 1.45), 60, 4, (.2, -.3, 1.5))

    def cuerpo(t):
        k = s01(t, a0 - .5, a0 + .45)
        parado(m), relajado(m, 'R')
        m.apunta(['upperarm01.L', 'upperarm02.L'], (.28, -.50, -.70 + .06 * k))
        m.antebrazo('L', (-.10 + .02 * math.sin((t - a0) * 3), -.20, .97), (1, .1, 0))
        m.mano('L', .22, 5)
        m.cabeza(14 * k, -4 * k, 34 * k), m.espalda(3)
        b = s01(t, w(6, 'free') - .1, w(6, 'tattoo') + .1)
        gesto(m, (SUSTO, 1 - b), (dict(mouthSmile=.8, browOuterUp=.7, mouthPress=.3, eyeLookDown=.0), b), ojos=max(.12, parpadea(t, 9, -w(6, 'free') + .05)))
        m.aplica()
        e, q = m.pto('lowerarm01.L'), m.pto('wrist.L')
        d = (e + q) / 2
        return d + Vector((-.20 + .10 * (t - a0), -1.22 + .12 * (t - a0), .16)), d + Vector((-.05, 0, .075)), d + Vector((0, -.04, 0))
    m.marca_plana(cuerpo((a0 + FI['6']) / 2)[0])

    def pose(t):
        mueve(c, *cuerpo(t))
        m.marca_k(1.02 * s01(t, a0 + .15, w(6, 'tattoo') + .15))
    return pose, [m]


def p7():
    campo(1.2, 60, 26)
    ms = []
    for f in range(4):
        for i in range(f + 1):
            j = len(ms)
            p = ((i - f / 2) * 1.0, f * 1.02, 0)
            m = Hombre(p, hebras=48000) if not ms else Hombre(p, clon=ms[0])
            m.j, m.gris = j, j == 5
            m.tono(TONOS[j % 7], (1., .6, .7, .6, .5, .6, .6)[j % 7], (1., .6, .55, .8, .45, .7, .5)[j % 7])
            if m.gris:
                m.tono(1, 0, .42, (1, 0, .62, 1))
            ms.append(m)
    luces(260, 420)
    foco('sol', 'SUN', (-20, -30, 30), (0, 0, 0), 1.3, .2, (1, .9, .8))
    a0, t0 = IN['7'], w(7, 'nine')
    ms[0].ensucia(.3, .14)
    c = camara((0, -5, 2.6), (0, 1.4, 1.2), 40, 5, (0, 1, 1.4))

    def pose(t):
        gesto(ms[0], (FELIZ, 1), ojos=parpadea(t, 9, -a0 - .5))
        for m in ms:
            q = rebote(t, t0 + .05 * m.j, .45) if not m.gris else 0
            parado(m)
            relajado(m, 'L')
            if m.gris:
                relajado(m, 'R', (0, 0, 0), .24)
                m.cabeza(30), m.espalda(10)
            else:
                m.apunta(['upperarm01.R', 'upperarm02.R'], mez((-.30, .02, -.95), (-.50, -.30, -.60), q))
                m.antebrazo('R', mez((-.14, -.25, -.95), (.12, -.72, .62), q), mez((.25, -1, 0), (.1, .5, .8), q))
                m.mano('R', .3 + 1.0 * min(1, max(0, q)))
                m.apunta(['finger1-1.R', 'finger1-2.R', 'finger1-3.R'], mez((-.2, -.6, -.7), (.05, .1, 1), min(1, max(0, q))))
                m.cabeza(-4 * q, 0, 5 * math.sin(t * 4 + m.j)), m.espalda(-3 * q)
            m.mueve_raiz = Vector((0, 0, 0 if m.gris else .06 * abs(math.sin((t - t0) * 7 + m.j)) * s01(t, w(7, 'people'), w(7, 'survive'))))
            m.aplica()
        a = s01(t, a0 - .3, FI['7'])
        mueve(c, mez((0, -4.9, 1.75), (0, -4.0, 2.7), a), (0, 1.5, 1.20), (0, .6, 1.5))
    return pose, ms


def con_sombrero(m):
    v = sombrero(None)
    v.rotation_mode = 'QUATERNION'
    v.location, v.scale = (0, -.048, 1.742), (1.03, 1.0, 1.05)
    m.pega(v, 'head')
    m.som = [i for i, x in enumerate(m.pegados) if x[0] is v][0]
    m.som0 = m.pegados[m.som][2].copy()
    return v


def ladea(m, x, y):
    o, h, _ = m.pegados[m.som]
    m.pegados[m.som] = (o, h, m.som0 @ Euler((math.radians(x), math.radians(y), 0)).to_matrix().to_4x4())


def p8():
    ci = campo(1.0, 150)
    m = Hombre(hebras=30000, gorro=True)
    con_sombrero(m)
    luces(150, 320)
    foco('relleno', 'AREA', (2.2, -3, .8), (0, 0, 1.6), 45, 1.5, (.8, .88, 1))
    a, b = w(8, 'hit') - .12, FI['8'] - .28
    T0 = [a + (b - a) * i / 6 for i in range(7)]
    g = np.random.default_rng(4)
    R = [Rayo((g.uniform(-3, 3), 5, 15), (0, -.05, 1.89), 70 + i, .011, 11, 1100, 110, .16) for i in range(7)]
    h = Humo(16, [lambda: m.pto('head', True) + Vector((0, 0, .10))], (.13, .13, .14), .13, .5, 1.1, 9, 1.3, .09)
    c = camara((0, -3, 1.5), (0, 0, 1.55), 40, 3.2, (0, -.1, 1.6))
    a0 = IN['8']

    def pose(t):
        ks = [chispa(t, x, .22) for x in T0]
        for r, x in zip(R, ks):
            r.k(x)
        K = max(ks)
        ci.default_value = 1.0 + 1.5 * K
        n = sum(t >= x for x in T0)
        q = tiembla(t, 6 * K)
        parado(m, 6)
        for l, s in (('L', 1), ('R', -1)):
            m.apunta([f'upperarm01.{l}', f'upperarm02.{l}'], jit(mez((s * .30, .02, -.95), (s * .85, -.1, -.35), K), q))
            m.antebrazo(l, jit(mez((s * .14, -.25, -.95), (s * .75, -.45, .1), K), q), mez((-s * .25, -1, 0), (0, -.3, 1), K))
            m.mano(l, .3 - .25 * K, 8 * K)
        m.cabeza(-3 + q[1] * .7 + 7 * K, q[2] * .7, q[0] * .7), m.espalda(q[0] * .5, q[1] * .5, q[2] * .5)
        harto = dict(eyeBlink=.32, mouthFrown=.5, browDown=.35, mouthPress=.4)
        gesto(m, (APRIETA, K), (FELIZ, .6 * (n == 0)), (harto, (1 - K) * (n > 0)), ojos=parpadea(t, 9, -a0 - .35))
        m.ensucia(.95 * n / 7, .45 * n / 7)
        ladea(m, q[0] * .8, 1.6 * n * (-1) ** n)
        m.aplica()
        cam = mez((.25, -3.3, 1.35), (.05, -2.25, 1.52), s01(t, a0, FI['8']))
        h.pon(t, T0[0], cam, n / 7)
        mueve(c, Vector(cam) + Vector(tiembla(t, .01 * K)), (0, 0, 1.68), (0, -.15, 1.65))
    return pose, [m]


def p9():
    ci = casa()
    m = Hombre((.57, .06, .03), botas=False, hebras=30000, gorro=True)
    con_sombrero(m)
    foco('cara', 'AREA', (.3, -2.2, 1.9), (.57, 0, 1.6), 14, .5, (1, .9, .8))
    t0, a0 = w(9, 'inside'), IN['9']
    R = [Rayo((1.5, 6, 18), (.1, .55, 2.85), s, .014, 14, 2600, 110, .15) for s in (81, 86)]
    L = foco('dentro', 'POINT', (.5, -.2, 1.6), (0, 0, 1), 0, .1, (.7, .8, 1))
    h = Humo(26, [(.57, -.5, 1.65), (-.5, -.5, 1.9), (.1, .5, 2.8)], (.14, .14, .15), .22, .7, 1.1, 11, 1.5, .15)
    c = camara((0, -5.5, 1.5), (0, 0, 1.5), 40, 4)
    k5 = Corriente(m, 5, .003, False)

    def pose(t):
        k = chispa(t, t0, .75)
        R[0].k(k if int(t * 15) % 2 else 0), R[1].k(0 if int(t * 15) % 2 else k)
        ci.default_value = .85 + 1.5 * k
        L.data.energy = 60 * k
        q = tiembla(t, 6 * k)
        on = s01(t, a0 + .15, a0 + .6)
        ya = t >= t0
        parado(m), relajado(m, 'L', q)
        ol = .22 * math.sin(t * 11) * (not ya)
        m.apunta(['upperarm01.R', 'upperarm02.R'], jit(mez((-.30, .02, -.95), (-.42, -.35, -.55), on), q))
        m.antebrazo('R', jit(mez((-.14, -.25, -.95), (-.06 + ol, -.25, .95), on), q), mez((.25, -1, 0), (1, -.1, 0), on))
        m.mano('R', .05, 6)
        m.cabeza(q[0] * .7, 6 * math.sin(t * 3) + q[2] * .7, 0)
        gesto(m, (FELIZ, 1 - ya), (APRIETA, ya * k), (SUSTO, ya * (1 - k)), ojos=parpadea(t, 9, -a0 - .5))
        m.ensucia(.3 + .6 * s01(t, t0, t0 + .2), .15 + .30 * s01(t, t0, t0 + .2))
        ladea(m, q[0], q[1] + 9 * ya)
        m.aplica()
        k5.pon(t)
        k5.o.hide_render = k < .1
        a = s01(t, a0, t0)
        cam = mez((-.6, -6.2, 1.35), (.25, -4.3, 1.50), a)
        h.pon(t, t0 + .1, cam, 1)
        mueve(c, Vector(cam) + Vector(tiembla(t, .015 * k)), mez((0, 0, 1.62), (.20, 0, 1.72), a), (.5, -.1, 1.6))
    return pose, [m]


def p10a():
    ci = casa()
    m = Hombre(erizo=1., botas=False)
    m.ensucia(.85, .40)
    a0, fin = IN['10a'], w(10, 'indoors')
    R = Rayo((-6, 60, 45), (-9, 62, 0), 91, .10, 16, 0, 60, .15)
    c = camara((-.2, -6, 1.3), (0, 0, 1.4), 38, 4)
    foco('puerta', 'AREA', (-.55, .9, 1.9), (-.55, -1.5, .6), 9, .6, (1, .68, .35))

    def pose(t):
        k = chispa(t, w(10, 'hear'), .5)
        R.k(k)
        ci.default_value = .85 + .9 * k
        d = (t - a0) / (fin + .25 - a0)
        x1, x2 = min(1, max(0, d / .70)), s01(d, .66, 1.0)
        x, y = 2.35 - 2.90 * x1, -1.55 + 1.75 * x2
        m.rig.rotation_euler[2] = math.radians(-76 - 104 * s01(d, .58, .80))
        f, an = t * 13, 1 - s01(d, .92, 1.05)
        for l, s in (('L', 1), ('R', -1)):
            fa = f + (0 if s > 0 else math.pi)
            z, z2 = math.sin(fa), math.cos(fa)
            m.pierna(l, (12 + 44 * z) * an, (30 + 48 * max(-.5, z2)) * an + 2, 3, (-18 * z2 - 8) * an, 3)
            up = 1 - .85 * x2
            m.apunta([f'upperarm01.{l}', f'upperarm02.{l}'], mez((s * .35, -.1, -.9), (s * .55, -.15 + .15 * math.sin(f + s), .80), up))
            m.antebrazo(l, mez((s * .2, -.6, -.6), (s * (.12 + .22 * math.sin(f * 1.3 + s)), -.2, .97), up), (-s, 0, 0))
            m.mano(l, .08, 9)
        m.espalda(12 * an), m.cabeza(-16 * an, 5 * math.sin(f), 14 * (1 - x2))
        gesto(m, (GRITO, 1.1))
        m.mueve_raiz = Vector((x, y, .07 * abs(math.sin(f + .8)) * an + .1 * s01(y, -.75, -.35)))
        m.aplica()
        a = s01(t, a0, FI['10a'])
        mueve(c, mez((.35, -6.0, 1.2), (-.25, -4.7, 1.35), a), mez((.35, 0, 1.45), (-.1, 0, 1.5), a), (0, -1.2, 1.3))
    return pose, [m]


def p10b():
    ci = campo(1.15, 150)
    m = Hombre()
    v = club(m)
    luces(150, 300)
    c = camara(*CAM1, 35, 2.8, (0, -.1, 1.5))
    a0 = IN['10b']
    R = Rayo((-30, 120, 80), (-24, 118, 0), 95, .16, 14, 0, 60, .15)

    def pose(t):
        k = chispa(t, w(10, 'find') - .05, .4)
        R.k(k)
        ci.default_value = 1.15 + .9 * k
        b = s01(t, a0, w(10, 'out') + .1)
        pose_golf(m, (t - DUR) * b, rebote(t, a0 - .1, .55)), cadera(m)
        m.cabeza(-6, 0, 6), m.espalda(-4)
        gesto(m, (FELIZ, 1), ojos=max(parpadea(t, 9, -a0 - .35), .9 * s01(t, a0 + .5, a0 + .6) * 0))
        m.aplica()
        empuna(m, v)
        mueve(c, mez((.12, -2.1, 1.5), CAM1[0], b), mez((-.08, 0, 1.62), CAM1[1], b), (0, -.1, 1.5))
    return pose, [m, v]


_q = {}


def grabar(mov):
    for o in mov:
        if isinstance(o, Hombre):
            o.clave()
            continue
        o.keyframe_insert('location'), o.keyframe_insert('scale')
        if o.rotation_mode == 'QUATERNION':
            if o.name in _q and _q[o.name].dot(o.rotation_quaternion) < 0:
                o.rotation_quaternion = -o.rotation_quaternion
            _q[o.name] = o.rotation_quaternion.copy()
            o.keyframe_insert('rotation_quaternion')
        else:
            o.keyframe_insert('rotation_euler')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    sal, esc, mue, cuales = Path(a[0]).resolve(), int(a[1]), int(a[2]), a[3]
    paso = int(a[4]) if len(a) > 4 else 1
    sal.mkdir(parents=True, exist_ok=True)
    orden = [x[0] for x in PLANOS] if cuales == 'todos' else cuales.split(',')
    for nombre, t0, t1 in sorted([x for x in PLANOS if x[0] in orden], key=lambda x: orden.index(x[0])):
        fs = list(range(round(t0 * FPS), round(t1 * FPS)))
        fs = fs[min(paso // 2, len(fs) - 1)::paso] if paso > 1 else fs
        fs = [f for f in fs if not (sal/f'{f:05}.png').exists()]
        if not fs:
            continue
        try:
            t = time.time()
            S = prepara(esc, mue)
            _q.clear()
            bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
            S.render.use_motion_blur, S.render.motion_blur_shutter = True, .5
            S.render.use_persistent_data = True
            pose, mov = globals()['p' + nombre]()
            t2 = time.time()
            for f in fs:
                for k in (f - 1, f + 1, f):
                    S.frame_set(k)
                    pose(k / FPS)
                    grabar(mov)
                    S.camera.keyframe_insert('location'), S.camera.keyframe_insert('rotation_quaternion')
                S.frame_set(f)
                tmp = sal/f'_{f:05}.png'
                S.render.filepath = str(tmp)
                bpy.ops.render.render(write_still=True)
                tmp.replace(sal/f'{f:05}.png')
            print(f'PLANO {nombre}: montaje {t2 - t:.1f}s, {len(fs)} fotogramas a {(time.time() - t2) / len(fs):.2f}s', flush=True)
        except Exception:
            print(f'FALLO {nombre}: ' + traceback.format_exc(), flush=True)
    print('FIN', flush=True)

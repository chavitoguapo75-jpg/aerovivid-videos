"""Uso: blender -b --factory-startup -P animar.py -- salida escala muestras planos|todos [paso]   (continua si se corta)"""
import json, math, sys, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from base import *  # noqa

FPS = 30
PAL = json.load(open(A/'palabras.json'))


def w(fr, palabra, fin=False):
    p = [x for x in PAL if x['frase'] == fr and x['palabra'].lower().strip('.,!?') == palabra.lower()][0]
    return p['fin' if fin else 'inicio']


def ini(fr):
    return [x for x in PAL if x['frase'] == fr][0]['inicio'] - .08


DUR = round(PAL[-1]['fin'] + .22, 2)
C = [0, ini(2), w(2, "That's") - .05, ini(3), w(3, 'five') - .05, ini(4), ini(5), w(5, 'and') - .04, ini(6), ini(7), ini(8), ini(9), ini(10), w(10, 'Or') - .08, DUR]
C = [round(x * FPS) / FPS for x in C]
NOM = ['1', '2a', '2b', '3a', '3b', '4', '5a', '5b', '6', '7', '8', '9', '10a', '10b']
PLANOS = [(n, a, b) for n, a, b in zip(NOM, C, C[1:])]
IN = {n: a for n, a, b in PLANOS}
FI = {n: b for n, a, b in PLANOS}


def s01(t, a, b):
    x = min(1, max(0, (t - a) / (b - a)))
    return x * x * x * (x * (6 * x - 15) + 10)


def frena(t, a, b, p=3):
    return 1 - (1 - min(1, max(0, (t - a) / (b - a)))) ** p


def rebote(t, a, d=.45):
    """llega a 1 pasandose un poco"""
    x = max(0, (t - a) / d)
    return 0 if x <= 0 else 1 - math.exp(-5 * x) * math.cos(9 * x)


def chispa(t, t0, largo=.5):
    """parpadeo de un rayo: varias descargas seguidas"""
    x = (t - t0) / largo
    if not 0 <= x < 1:
        return 0.
    return (1, 1, .35, .9, .25, .75, .15, .5, .3, .15, .05)[min(10, int(x * 11))]


def mez(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def tiembla(t, amp, semilla=0):
    return [amp * math.sin(t * f + semilla * 1.7 + i) for i, f in enumerate((97, 113, 131))]


class Humo:
    def __init__(self, n, origenes, color, tam=.1, sube=.5, vida=1.6, semilla=1, op=.5, abre=.12):
        self.c, self.o, self.g = cartas(n, semilla, color), origenes, np.random.default_rng(semilla)
        self.q = [(self.g.random(), self.g.normal(size=3), self.g.uniform(0, 6), self.g.uniform(.7, 1.3), self.g.integers(len(origenes))) for _ in range(n)]
        self.t, self.s, self.v, self.p, self.a = tam, sube, vida, op, abre

    def pon(self, t, desde, cam, k=1.):
        for c, (f, d, a, e, i) in zip(self.c, self.q):
            x = ((t - desde) / self.v - f)
            x = x % 1 if x > 0 else -1
            o = Vector(self.o[i]() if callable(self.o[i]) else self.o[i])
            if x < 0:
                carta(c, o, .001, 0, a, cam)
                continue
            y = 1 - (1 - x) ** 2
            p = o + Vector((d[0] * self.a * y + .06 * y, d[1] * self.a * y, self.s * y * e))
            carta(c, p, self.t * e * (.35 + 1.5 * y), self.p * k * min(1, x * 8) * (1 - x) ** 1.3, a + x * .8, cam)


def de_pie(m, abre=5):
    for l, s in (('i', 1), ('d', -1)):
        m.r('cadera' + l, 0, -s * abre, 0)
        m.r('tobillo' + l, 0, s * abre, 0)


def luces(clave=130, borde=260, x=1, tibio=(1, .88, .74)):
    foco('borde', 'AREA', (3 * x, 4, 3.5), (0, 0, 1.2), borde, 2., (.65, .78, 1))
    foco('clave', 'AREA', (-2.5 * x, -3.5, 2.6), (0, 0, 1.2), clave, 2., tibio)
    foco('hierba', 'AREA', (0, 6, 9), (0, 5, 0), 900, 9., (.8, .9, 1))


def pos_h(o):
    return o.matrix_world.translation.copy()


def act():
    bpy.context.view_layer.update()


def golfista(m):
    de_pie(m)
    m.puno('d', 1)
    m.puno('i', .35)
    g = palo_golf(m.h['manod'])
    g.location, g.rotation_euler = (0, 0, -.072), (math.radians(165), 0, 0)
    return g


CAM1 = ((.38, -3.55, .62), (0, 0, 1.52))


def pose_golf(m, t, late=0.):
    m.r('hombrod', -172 + 1.5 * math.sin(t * 2), 12, 0)
    m.r('codod', -8)
    m.r('hombroi', 8, -14, 0)
    m.r('codoi', -35)
    m.r('cabeza', -14, 0, 4 * math.sin(t * 1.5))
    m.r('torso', 0, 0, 0)


# ---------------------------------------------------------------- planos
def p1():
    ci = campo(1.1, 150)
    m = Muneco()
    g = golfista(m)
    pose_golf(m, 0)
    act()
    top = g.matrix_world @ Vector((0, .05, .86))
    R = [Rayo((x, 5, 17), top, s, .011, 14, 1500, 110, .17) for x, s in ((1.2, 4), (.2, 9))]
    luces()
    c = camara(*CAM1, 35, 2.8, (0, 0, 1.5))
    t0 = w(1, 'hits')

    def pose(t):
        pose_golf(m, t)
        k = chispa(t, t0, .85)
        R[0].k(k if int(t * 15) % 3 else 0), R[1].k(0 if int(t * 15) % 3 else k)
        ci.default_value = 1.1 + 2.2 * k + .9 * chispa(t, .25, .35)
        if t >= t0:
            q = tiembla(t, 5)
            m.r('torso', q[0], q[1], q[2])
            m.r('cabeza', -14 + 2 * q[1], q[2], 2 * q[0])
            m.r('hombroi', 8 + q[2], -14 - 70 * rebote(t, t0, .3) + 2 * q[0], 0)
            m.r('codoi', -35 + 3 * q[1])
            m.puno('i', .05)
        m.valor('hollin', .9 * s01(t, t0, t0 + .7))
        a = s01(t, .2, t0)
        z = tiembla(t, .012 * k)
        mueve(c, Vector(mez(CAM1[0], (.28, -3.0, .60), a)) + Vector(z), mez(CAM1[1], (0, 0, 1.62), a), (0, 0, 1.5))
    return pose, [m]


def p2a():
    campo(1.1, 60)
    m = Muneco()
    de_pie(m)
    m.valor('hollin', 1.)
    tr = trofeo(m.h['manoi'])
    tr.rotation_euler, tr.location = (0, 0, 0), (-.01, -.035, -.05)
    m.puno('i', .75)
    m.puno('d', .3)
    luces(170, 260, -1)
    c = camara((-.25, -1.9, 1.45), (.04, 0, 1.45), 45, 2.5, (0, -.1, 1.6))
    h = Humo(12, [lambda: pos_h(m.h['cabeza']) + Vector((0, 0, .25))], (.10, .10, .11), .12, .55, 1.5, 3, 1.3, .05)
    g = np.random.default_rng(2)
    cols = [plano('conf%d' % i, q, .4) for i, q in enumerate(((.9, .03, .05), (.02, .25, .9), (.95, .6, .02), (.02, .6, .15), (.8, .1, .6), (.9, .9, .9)))]
    conf = []
    for i in range(170):
        o = malla('conf', np.array([(-1, -.6, 0), (1, -.6, 0), (1, .6, 0), (-1, .6, 0)]) * .019, [(0, 1, 2, 3)], cols[i % 6], None, None, False)
        conf.append((o, g.uniform(-.85, .85), g.uniform(-.8, .7), g.uniform(1.7, 4.0), g.uniform(.8, 1.3), g.uniform(-9, 9, 3), g.uniform(0, 6, 3)))
    a0 = IN['2a']

    def pose(t):
        k = rebote(t, a0 + .12, .5)
        m.r('hombroi', -20 - 78 * k, -12, 0)
        m.r('codoi', -20 - 78 * k)
        m.r('manoi', 0, 0, 0)
        # el trofeo siempre vertical
        act()
        tr.rotation_mode = 'QUATERNION'
        tr.rotation_quaternion = m.h['manoi'].matrix_world.to_quaternion().inverted()
        m.r('hombrod', 5, 10, 0)
        m.r('codod', -20)
        m.r('cabeza', 0, 7 * math.sin(t * 2.2), -14 * s01(t, a0 + .8, a0 + 1.5))
        for o, x, y, z, v, gi, f in conf:
            q = t - a0
            o.location = (x + .06 * math.sin(3 * q + f[0]), y, z - v * q)
            o.rotation_euler = gi * q + f
        cam = (-.25 + .12 * (t - a0), -1.95 + .08 * (t - a0), 1.47)
        h.pon(t + 2, a0, cam)
        mueve(c, cam, (.05, 0, 1.47), (0, -.1, 1.6))
    return pose, [m, tr] + [x[0] for x in conf]


def fundir(m):
    act()
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and (lambda r: r == m.h['raiz'])(raiz(o))]
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        M = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = M
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return bpy.context.view_layer.objects.active


def raiz(o):
    while o.parent:
        o = o.parent
    return o


def p2b():
    ci = campo(1.15, 60, 2)
    m = Muneco()
    de_pie(m)
    m.r('hombroi', 0, -7, 0), m.r('hombrod', 0, 7, 0), m.r('codoi', -12), m.r('codod', -12)
    u = fundir(m)
    g = np.random.default_rng(1)
    n = 0
    for i in range(100):
        for j in range(150):
            x, y = (i - 49.5) * .95 + g.uniform(-.1, .1), j * .95 + g.uniform(-.1, .1)
            o = bpy.data.objects.new('x', u.data)
            o.location, o.rotation_euler = (x, y, 0), (0, 0, g.uniform(-.25, .25))
            bpy.context.scene.collection.objects.link(o)
            n += 1
    bpy.data.objects.remove(u)
    assert n == 15000
    X = (.475 + 3 * .95, 13 * .95, 1.85)
    R = [Rayo((X[0] + 2, X[1] + 4, 34), X, s, .028, 15, 7000, 110, .15) for s in (21, 33)]
    foco('sol', 'SUN', (-30, -40, 50), (0, 20, 0), 1.6, .3, (1, .9, .8))
    c = camara((0, -9, 6), (0, 16, 1), 38, 8)
    a0, t0 = IN['2b'], w(2, 'fifteen')

    def pose(t):
        k = chispa(t, t0, 1.0)
        R[0].k(k if int(t * 15) % 2 else 0), R[1].k(0 if int(t * 15) % 2 else k)
        ci.default_value = 1.15 + 1.6 * k
        a = frena(t, a0 - .1, FI['2b'], 2)
        mueve(c, mez((0, -3.5, 2.6), (0, -9, 8.5), a), mez((0, 12, 1.4), (1.2, 19, .9), a), (X[0], X[1], 1))
    return pose, []


def malvavisco():
    """escena 3: el muneco asa un malvavisco en el rayo"""
    ci = campo(.75, 60)
    m = Muneco()
    m.h['raiz'].rotation_euler[2] = math.radians(52)
    de_pie(m, 7)
    for l, s in (('i', 1), ('d', -1)):
        m.r('hombro' + l, -62, s * 16, 0)
        m.r('codo' + l, -22)
        m.puno(l, 1)
    act()
    a, b = pos_h(m.h['manod']), pos_h(m.h['manoi'])
    ini_ = (a + b) / 2 + Vector((0, 0, -.06))
    fin = Vector((.98, -.62, 1.42))
    d = (fin - ini_).normalized()
    v, q = tubos([(np.array([ini_ - d * .25, ini_, fin]), np.array([.009, .008, .005]))], 12)
    malla('vara', v, q, plano('vara', (.12, .06, .03), .8))
    n = N('malva')
    z, g = n('TexNoise', Scale=16., Detail=8.), n('TexCoord')
    n.u(g, z, 3, 0)
    kk = n('Value')
    kk.name = 'tostado'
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
    n.u(z, bu, 0, 'Height')
    n.u(bu, bs, 0, 'Normal')
    n.u(bs, n.out)
    M = perfil('malvavisco', [(-.055, .01, .01), (-.058, .036, .036), (-.045, .043, .043), (0, .045, .045), (.045, .043, .043), (.058, .036, .036), (.055, .01, .01)], n.m, None, 48, 60, 2)
    M.location = fin
    M.rotation_mode = 'QUATERNION'
    M.rotation_quaternion = d.to_track_quat('Z', 'Y')
    base = Vector((1.18, -.52, 0))
    R = [Rayo((1.6, .5, 14), base, s, .014, 10, 170, 100, .07) for s in (51, 52, 57, 58)]
    luces(110, 200)
    return ci, m, fin, R, kk, M


def rayo_vivo(R, t, ci, base_):
    i = int(t * 15)
    j = (i * 7) % len(R)
    k = .75 + .25 * math.sin(i * 2.7)
    for q, r in enumerate(R):
        r.k(k if q == j else 0)
    ci.default_value = base_ + .35 * k


def p3a():
    ci, m, fin, R, kk, M = malvavisco()
    c = camara((.55, -4.2, 1.2), (.45, 0, 1.35), 35, 2.8, (.3, -.2, 1.4))
    a0 = IN['3a']

    def pose(t):
        rayo_vivo(R, t, ci, .75)
        q = tiembla(t, .5)
        m.r('cabeza', 4 + q[0], q[1], 12)
        m.r('torso', 2 + q[1], 0, 0)
        kk.outputs[0].default_value = .22 * s01(t, a0, FI['3a'])
        a = s01(t, a0 - .5, FI['3a'] + .5)
        mueve(c, mez((.65, -4.3, 1.15), (.65, -3.4, 1.25), a), (.52, 0, 1.42), (.3, -.3, 1.4))
    return pose, [m]


def p3b():
    ci, m, fin, R, kk, M = malvavisco()
    a0 = IN['3b']
    h = Humo(14, [fin + Vector((0, 0, .04))], (.12, .11, .11), .07, .35, .9, 5, 1.3, .03)
    c = camara((1.6, -1.35, 1.40), fin, 35, 2.4)

    def pose(t):
        rayo_vivo(R, t, ci, .75)
        q = tiembla(t, .5)
        m.r('cabeza', 4 + 12 * s01(t, w(3, 'surface'), w(3, 'Sun')), q[1], 12)
        kk.outputs[0].default_value = .22 + .78 * s01(t, a0, w(3, 'surface'))
        s = 1 - .28 * s01(t, a0 + .2, w(3, 'Sun'))
        M.scale = (s, s, s * .95)
        cam = mez((1.62, -1.62, 1.40), (1.39, -1.21, 1.43), s01(t, a0, FI['3b']))
        h.pon(t, a0 + .15, cam)
        mueve(c, cam, fin + Vector((-.02, .0, .035)), fin)
    return pose, [m, M]


class Corriente:
    """arcos que recorren la superficie del muneco"""

    def __init__(self, m, n=7, fuerza=16, r=.0016):
        e = luz('arco', (.50, .66, 1), fuerza)
        self.m, self.n, self.r = m, n, r
        self.o = malla('arcos', np.zeros((3, 3)), [(0, 1, 2)], e)
        self.mat = e
        self.u = -1

    def pon(self, t, k=1., tramo=None):
        i = int(t * 15)
        if i == self.u:
            return
        self.u = i
        g = np.random.default_rng(1000 + i)
        dep = bpy.context.evaluated_depsgraph_get()
        act()
        cu = []
        H = self.m.h
        rutas = [('hombro' + l, .056, 'codo' + l, .046, 'mano' + l, .03) for l in 'id'] + [('cadera' + l, .085, 'rodilla' + l, .055, 'tobillo' + l, .036) for l in 'id']
        for q in range(self.n):
            f = rutas[q % 4]
            pts = []
            a0, giro = g.uniform(0, 6.28), g.normal() * 1.2
            for (h1, r1), (h2, r2) in (((f[0], f[1]), (f[2], f[3])), ((f[2], f[3]), (f[4], f[5]))):
                p, z = pos_h(H[h1]), pos_h(H[h2])
                d = (z - p).normalized()
                x = d.orthogonal().normalized()
                y = d.cross(x)
                for s in np.linspace(0, 1, 26):
                    a = a0 + giro * len(pts) / 26 + g.normal() * .22
                    rr = r1 + (r2 - r1) * s + .007 + abs(g.normal()) * .005
                    pts.append(p + (z - p) * s + (x * math.cos(a) + y * math.sin(a)) * rr)
            cu.append((np.array(pts), np.full(len(pts), self.r) * g.uniform(.5, 1.2)))
        # torso: rayos sobre la malla real, por delante
        T_ = [o for o in H['torso'].children if o.name.startswith('torso')][0]
        ev = T_.evaluated_get(dep)
        inv = T_.matrix_world.inverted()
        for q in range(max(2, self.n - 3)):
            x, z = g.uniform(-.13, .13), .41
            fx = g.uniform(-.12, .12)
            pts = []
            for s in np.linspace(0, 1, 40):
                xx, zz = x + (fx - x) * s + .022 * math.sin(s * g.uniform(8, 9) + q) + g.normal() * .0045, .40 - .36 * s
                ok, pp, no, _ = ev.ray_cast(Vector((xx, -1, zz)), Vector((0, 1, 0)))
                if ok:
                    pts.append(T_.matrix_world @ (pp + no * (.005 + abs(g.normal()) * .004)))
            if len(pts) > 8:
                pts = np.array(pts)
                cu.append((pts, np.full(len(pts), self.r) * g.uniform(.5, 1.5)))
                j = len(pts) // 2
                b = pts[j:j + 9] + np.linspace(0, 1, len(pts[j:j + 9]))[:, None] * np.array([g.choice((-1, 1)) * .05, -.004, .01]) + g.normal(size=(len(pts[j:j + 9]), 3)) * .003
                cu.append((b, np.linspace(self.r * .7, self.r * .1, len(b))))
        v, c = tubos(cu, 6)
        v0 = self.o.data
        tmp = malla('tmp', v, c, self.mat)
        self.o.data = tmp.data
        bpy.data.objects.remove(tmp)
        bpy.data.meshes.remove(v0)
        self.mat.node_tree.nodes['Emission'].inputs[1].default_value = 16 * k * g.uniform(.6, 1.1)


def p4():
    ci = campo(.55, 150, 14)
    m = Muneco()
    de_pie(m, 8)
    m.valor('hollin', .35)
    luces(45, 160)
    a0 = IN['4']
    k = Corriente(m, 8)
    L = foco('arcos_luz', 'POINT', (.1, -.7, 1.4), (0, 0, 1.2), 14, .2, (.5, .65, 1))
    c = camara((.5, -1.5, 1.3), (0, 0, 1.3), 45, 2.8)

    def pose(t):
        q = tiembla(t, 1.6)
        for l, s in (('i', 1), ('d', -1)):
            m.r('hombro' + l, q[0] - 8, -s * (42 + q[1]), 0)
            m.r('codo' + l, -38 + 2 * q[2])
            m.puno(l, .1)
        m.r('cabeza', 14 + q[0], q[1], -10 + 26 * s01(t, a0 + .4, FI['4'] - .5))
        m.r('torso', q[2], q[0], 0)
        k.pon(t)
        L.data.energy = 14 * (.4 + .6 * abs(math.sin(int(t * 15) * 2.1)))
        a = s01(t, a0 - .3, FI['4'] + .3)
        mueve(c, mez((.75, -1.9, 1.05), (-.35, -1.45, 1.42), a), mez((0, 0, 1.18), (0, 0, 1.40), a), (0, -.12, 1.4))
    return pose, [m]


def p5a():
    campo(1.0, 60, 14, [(0, 0, .5)])
    m = Muneco()
    de_pie(m, 6)
    m.valor('hollin', .5)
    luces(150, 380, -1)
    act()
    tob = [m.h['tobillo' + l] for l in 'id']
    h = Humo(46, [lambda o=o: pos_h(o) + Vector((0, -.01, .235)) for o in tob], (.95, .97, 1.), .085, .40, .8, 7, 2.2, .05)
    foco('vapor', 'AREA', (.3, 1.2, 1.0), (0, 0, .4), 60, .8, (.85, .92, 1))
    c = camara((.45, -1.35, .42), (0, 0, .28), 42, 3.2, (0, -.1, .3))
    a0 = IN['5a']

    def pose(t):
        a = s01(t, w(5, 'sweat') - .2, w(5, 'steam'))
        q = tiembla(t, 2.2 * a)
        for i, l in enumerate('id'):
            m.r('tobillo' + l, q[i], (6 if l == 'i' else -6) + q[2 - i], q[1])
        cam = mez((.42, -1.30, .46), (.30, -1.02, .44), s01(t, a0, FI['5a']))
        h.pon(t, w(5, 'sweat') - .25, cam, .35 + .65 * a)
        mueve(c, cam, (0, 0, .31), (0, -.1, .3))
    return pose, [m]


def p5b():
    campo(1.1, 60, 26)
    m = Muneco()
    m.valor('hollin', .6)
    luces(150, 300, -1)
    act()
    B, t0, a0 = m.botas, w(5, 'fly'), IN['5b']
    ORI = {}
    for l, o in B.items():
        M = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = M
        ORI[l] = (o.location.copy(), o.scale.copy())
    h = Humo(34, [(x, -.03, .22) for x in (-.09, .09)], (.93, .95, .97), .15, .55, 1.0, 8, 2.2, .28)
    c = camara((.3, -3.6, .5), (0, 0, 1.2), 32, 2.8)

    def pose(t):
        q = max(0, t - t0)
        k = min(1, q * 20)
        salto = .16 * math.sin(math.pi * min(1, q / .42)) if q < .42 else 0
        m.h['raiz'].location = (0, 0, salto)
        ag = 0 if q == 0 else math.exp(-q * 4)
        z = tiembla(t, 1.5 if t < t0 else 0)
        for i, (l, s) in enumerate((('i', 1), ('d', -1))):
            v = (s * .33, -.30 if s > 0 else -.12, 4.6 if s > 0 else 4.15)
            p = ORI[l][0] + Vector((v[0] * q, v[1] * q, v[2] * q - 4.2 * q * q * .55))
            B[l].location = p
            m.pies[l].hide_render = t < t0
            B[l].rotation_euler = (s * 6.5 * q, 2.2 * q, s * 3 * q)
            m.r('cadera' + l, -34 * ag, -s * (5 + 22 * ag), 0)
            m.r('rodilla' + l, 55 * ag)
            m.r('tobillo' + l, 25 * ag, s * 5, 0)
            m.r('hombro' + l, z[0], -s * (12 + 95 * min(1, q * 7) * (ag * .8 + .2)), 0)
            m.r('codo' + l, -20 - 25 * ag + z[1])
            m.puno(l, .1)
        m.r('cabeza', -42 * s01(t, t0 + .1, t0 + .4) + 30 * s01(t, FI['5b'] - .3, FI['5b'] - .02), 0, 0)
        cam = (.32, -3.15, .42)
        h.pon(t, t0 - .02, cam, k * max(0, 1 - q / 1.0))
        mueve(c, cam, mez((0, 0, .95), (0, 0, 1.55), frena(t, t0, t0 + .5)), (0, 0, 1.2))
    return pose, [m] + list(B.values())


def p6():
    campo(1.0, 150, 20)
    m = Muneco(tatuaje=.25)
    de_pie(m)
    m.valor('hollin', .45)
    luces(120, 260)
    foco('piel', 'AREA', (-.5, -1.6, 1.9), (.15, -.3, 1.45), 22, .5, (1, .93, .86))
    a0 = IN['6']
    c = camara((.1, -1.5, 1.5), (.1, 0, 1.45), 60, 4, (.2, -.3, 1.5))

    def pose(t):
        k = s01(t, a0 - .4, a0 + .5)
        m.r('hombroi', -52 - 6 * k, -14, 0)
        m.r('codoi', -112, 0, 0)
        m.r('manoi', 0, 0, 0)
        m.puno('i', 1.)
        m.r('hombrod', 0, 8, 0)
        m.r('codod', -10)
        m.r('cabeza', 17 * k, 0, 36 * k + 6 * math.sin((t - a0) * 3))
        m.valor('tatuaje', 1.02 * s01(t, a0 + .15, w(6, 'tattoo') + .15))
        act()
        e, q = pos_h(m.h['codoi']), pos_h(m.h['manoi'])
        d = (e + q) / 2
        mueve(c, d + Vector((-.22 + .10 * (t - a0), -1.12 + .10 * (t - a0), .10)), d + Vector((-.03, 0, .03)), d + Vector((0, -.04, 0)))
    return pose, [m]


def p7():
    campo(1.15, 60, 26)
    ms = []
    for f in range(4):
        for i in range(f + 1):
            j = len(ms)
            gris = j == 5
            m = Muneco(((i - f / 2) * 1.02, f * 1.05, 0), base=(.16, .16, .165) if gris else (.93, .52, .035), nombre=f'm{j}')
            de_pie(m)
            m.gris, m.j = gris, j
            if not gris:
                m.valor('hollin', .35 + .06 * (j % 4))
            ms.append(m)
    luces(260, 420)
    foco('sol', 'SUN', (-20, -30, 30), (0, 0, 0), 1.3, .2, (1, .9, .8))
    a0, t0 = IN['7'], w(7, 'nine')
    c = camara((0, -5, 2.6), (0, 1.4, 1.2), 42, 5, (0, 1, 1.4))

    def pose(t):
        for m in ms:
            q = rebote(t, t0 + .05 * m.j, .45) if not m.gris else 0
            m.r('hombroi', 0, -8, 0), m.r('codoi', -15), m.puno('i', .3)
            m.r('hombrod', -165 * q, 10, 0), m.r('codod', -12)
            m.puno('d', q, 1)
            if m.gris:
                m.r('cabeza', 34, 0, 0), m.r('torso', 9), m.r('hombroi', -9, -3, 0), m.r('hombrod', -9, 3, 0), m.r('codoi', -5), m.r('codod', -5)
            else:
                m.r('cabeza', -5 * q, 0, 5 * math.sin(t * 4 + m.j))
                m.h['raiz'].location[2] = .05 * abs(math.sin((t - t0) * 7 + m.j)) * (t > w(7, 'survive'))
        a = s01(t, a0 - .3, FI['7'])
        mueve(c, mez((0, -5.6, 1.9), (0, -4.9, 3.0), a), (0, 1.5, 1.22), (0, .8, 1.4))
    return pose, ms


def p8():
    ci = campo(.95, 150)
    m = Muneco()
    so = sombrero(m.h['cabeza'])
    de_pie(m, 6)
    luces(150, 300)
    a, b = w(8, 'hit') - .12, FI['8'] - .28
    T0 = [a + (b - a) * i / 6 for i in range(7)]
    m.golpes = T0
    top = (0, 0, 1.92)
    g = np.random.default_rng(4)
    R = [Rayo((g.uniform(-3, 3), 5, 15), top, 70 + i, .011, 11, 1300, 110, .16) for i in range(7)]
    h = Humo(16, [lambda: pos_h(m.h['cabeza']) + Vector((0, 0, .18))], (.13, .13, .14), .13, .5, 1.1, 9, 1.3, .09)
    c = camara((0, -3, 1.5), (0, 0, 1.55), 40, 2.8, (0, -.1, 1.6))
    a0 = IN['8']

    def pose(t):
        k = [chispa(t, x, .22) for x in T0]
        for r, x in zip(R, k):
            r.k(x)
        K = max(k)
        ci.default_value = .95 + 1.6 * K
        n = sum(t >= x for x in T0)
        q = tiembla(t, 6 * K)
        m.r('torso', q[0], q[1], q[2])
        m.r('cabeza', -4 + q[1] + 8 * K, q[2], q[0])
        m.r('hombroi', q[0], -10 - 45 * K, 0), m.r('hombrod', q[2], 10 + 45 * K, 0)
        m.r('codoi', -18 - 30 * K), m.r('codod', -18 - 30 * K)
        m.puno('i', .3), m.puno('d', .3)
        m.valor('hollin', n / 7)
        so.rotation_euler = (math.radians(q[0]), math.radians(1.6 * n * (-1) ** n), 0)
        cam = mez((.25, -3.5, 1.25), (.05, -2.55, 1.45), s01(t, a0, FI['8']))
        h.pon(t, T0[0], cam, n / 7)
        mueve(c, Vector(cam) + Vector(tiembla(t, .01 * K)), (0, 0, 1.72), (0, -.1, 1.6))
    return pose, [m, so]


def casa(sombr=True):
    ci = campo(.8, 60, 26, [(0, .2, 1.75)])
    v = caseta((0, .6, 0))
    foco('bombilla', 'POINT', (.2, .5, 2.0), (0, 0, 0), 55, .06, (1, .62, .28))
    luces(60, 200, -1, (.8, .88, 1))
    foco('frente', 'AREA', (-3, -5, 4), (0, 0, 1.4), 170, 2.5, (.85, .92, 1))
    return ci


def p9():
    ci = casa()
    m = Muneco((.57, .10, .03), botas=False)
    so = sombrero(m.h['cabeza'])
    m.valor('hollin', .55)
    t0, a0 = w(9, 'inside'), IN['9']
    R = [Rayo((1.5, 6, 18), (.1, .55, 2.85), s, .014, 14, 2600, 110, .15) for s in (81, 86)]
    L = foco('dentro', 'POINT', (.5, .0, 1.6), (0, 0, 1), 0, .1, (.7, .8, 1))
    h = Humo(26, [(.57, -.5, 1.65), (-.5, -.5, 1.9), (.1, .5, 2.8)], (.14, .14, .15), .22, .7, 1.1, 11, 1.5, .15)
    c = camara((0, -5.5, 1.5), (0, 0, 1.5), 40, 4)
    k5 = Corriente(m, 5, 16, .003)

    def pose(t):
        k = chispa(t, t0, .75)
        R[0].k(k if int(t * 15) % 2 else 0), R[1].k(0 if int(t * 15) % 2 else k)
        ci.default_value = .8 + 1.6 * k
        L.data.energy = 90 * k
        q = tiembla(t, 6 * k)
        k5.pon(t)
        k5.o.hide_render = k < .1
        on = s01(t, a0 + .15, a0 + .6)
        m.r('hombrod', -150 * on + q[0], 14, 0), m.r('codod', -30, 0, 14 * math.sin(t * 11) * (t < t0))
        m.puno('d', .02)
        m.r('hombroi', q[1], -8, 0), m.r('codoi', -15)
        m.r('cabeza', q[0], 8 * math.sin(t * 3) + q[2], 0)
        m.valor('hollin', .5 + .5 * s01(t, t0, t0 + .2))
        a = s01(t, a0, t0)
        cam = mez((-.6, -6.2, 1.35), (.0, -4.9, 1.45), a)
        h.pon(t, t0 + .1, cam, 1)
        mueve(c, Vector(cam) + Vector(tiembla(t, .015 * k)), mez((0, 0, 1.62), (.05, 0, 1.75), a), (.4, 0, 1.6))
    return pose, [m, so]


def p10a():
    ci = casa()
    m = Muneco(botas=False)
    m.valor('hollin', .8)
    a0, tr, fin = IN['10a'], w(10, 'thunder'), w(10, 'indoors')
    R = [Rayo((-6, 60, 45), (-9, 62, 0), 91, .10, 16, 0, 60, .15)]
    c = camara((-.2, -6, 1.3), (0, 0, 1.4), 38, 4)
    L = foco('puerta', 'AREA', (-.55, .9, 1.9), (-.55, -1.5, .6), 25, .6, (1, .68, .35))

    def pose(t):
        k = chispa(t, w(10, 'hear'), .5)
        R[0].k(k)
        ci.default_value = .8 + .9 * k
        # corre de derecha a la puerta y entra
        d = (t - a0) / (fin + .25 - a0)
        x1 = min(1, max(0, d / .70))
        x2 = s01(d, .66, 1.0)
        x = 2.75 - 3.30 * x1
        y = -1.55 + 1.75 * x2
        m.h['raiz'].location = (x, y, .06 * abs(math.sin(t * 13)) + .1 * s01(y, -.75, -.35))
        m.h['raiz'].rotation_euler[2] = math.radians(-78 - 102 * s01(d, .58, .80)) if d < 1.2 else math.radians(-180)
        f = t * 13
        an = 1 - s01(d, .92, 1.05)
        for l, s in (('i', 1), ('d', -1)):
            z = math.sin(f + (0 if s > 0 else math.pi))
            z2 = math.cos(f + (0 if s > 0 else math.pi))
            m.r('cadera' + l, (-8 - 48 * z) * an, -s * 3, 0)
            m.r('rodilla' + l, (38 + 42 * max(-.6, z2)) * an)
            m.r('tobillo' + l, 8 * z)
            m.r('hombro' + l, -168 + 120 * x2 + 14 * math.sin(f * 1.0 + s), -s * 16, 0)
            m.r('codo' + l, -25 - 18 * math.sin(f * 1.3 + s))
            m.puno(l, .05)
        m.r('torso', 10 * an)
        m.r('cabeza', -8, 6 * math.sin(f), 0)
        a = s01(t, a0, FI['10a'])
        mueve(c, mez((.35, -6.1, 1.2), (-.25, -4.9, 1.35), a), mez((.35, 0, 1.45), (-.1, 0, 1.5), a), (0, -1, 1.2))
    return pose, [m]


def p10b():
    ci = campo(1.1, 150)
    m = Muneco()
    golfista(m)
    luces()
    c = camara(*CAM1, 35, 2.8, (0, 0, 1.5))
    a0 = IN['10b']
    R = Rayo((-30, 120, 80), (-24, 118, 0), 95, .16, 14, 0, 60, .15)

    def pose(t):
        k = chispa(t, w(10, 'find') - .05, .4)
        R.k(k)
        ci.default_value = 1.1 + .9 * k
        pose_golf(m, t - DUR)
        b = s01(t, a0, w(10, 'out') + .1)
        # sube el palo, terco, hasta quedar igual que al inicio del video
        m.r('hombrod', -172 * rebote(t, a0 - .1, .55) + 1.5 * math.sin((t - DUR) * 2) * b, 12, 0)
        mueve(c, mez((.1, -2.3, 1.35), CAM1[0], b), mez((-.05, 0, 1.6), CAM1[1], b), (0, 0, 1.5))
    return pose, [m]


def grabar(mov):
    for o in mov:
        if isinstance(o, Muneco):
            o.clave()
        else:
            o.keyframe_insert('location')
            o.keyframe_insert('scale')
            o.keyframe_insert('rotation_quaternion' if o.rotation_mode == 'QUATERNION' else 'rotation_euler')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    sal, esc, mue, cuales = Path(a[0]).resolve(), int(a[1]), int(a[2]), a[3]
    paso = int(a[4]) if len(a) > 4 else 1
    sal.mkdir(parents=True, exist_ok=True)
    (A/'planos.json').write_text(json.dumps(dict(dur=DUR, planos=PLANOS)))
    for nombre, t0, t1 in PLANOS:
        if cuales != 'todos' and nombre not in cuales.split(','):
            continue
        fs = list(range(round(t0 * FPS), round(t1 * FPS)))
        fs = fs[min(paso // 2, len(fs) - 1)::paso] if paso > 1 else fs
        fs = [f for f in fs if not (sal/f'{f:05}.png').exists()]
        if not fs:
            continue
        try:
            t = time.time()
            S = prepara(esc, mue)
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
                    S.camera.keyframe_insert('location')
                    S.camera.keyframe_insert('rotation_quaternion')
                S.frame_set(f)
                tmp = sal/f'_{f:05}.png'
                S.render.filepath = str(tmp)
                bpy.ops.render.render(write_still=True)
                tmp.replace(sal/f'{f:05}.png')
            print(f'PLANO {nombre}: montaje {t2 - t:.1f}s, {len(fs)} fotogramas a {(time.time() - t2) / len(fs):.2f}s', flush=True)
        except Exception:
            print(f'FALLO {nombre}: ' + traceback.format_exc(), flush=True)
    print('FIN', flush=True)

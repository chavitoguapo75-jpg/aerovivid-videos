"""Anima y renderiza el video. El reloj es voz_A.json / palabras_A.json (30 fps).
Uso: blender -b --factory-startup -P animar.py -- salida escala(%) muestras planos|todos [paso]
Los fotogramas que ya existen se saltan: si se corta, se vuelve a lanzar igual.
"""
import math
import sys
import time
import traceback
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).parent))
import escenas as E  # noqa: E402
from escenas import BOLA, GOTA, LAT, LON, R, desde, marco, pos  # noqa: E402

FPS = 30
PLANOS = [('1', 0, 2.2), ('2a', 2.2, 3.3), ('2b', 3.3, 4.4), ('2c', 4.4, 5.65), ('3', 5.65, 8.3), ('4', 8.3, 10.45),
          ('5', 10.45, 13.0), ('6', 13.0, 15.3), ('7', 15.3, 17.8), ('8', 17.8, 20.0), ('9', 20.0, 21.75),
          ('10a', 21.75, 23.4), ('10b', 23.4, 24.95), ('11', 24.95, 27.4)]


def s01(t, a, b):
    """paso suave de 0 a 1 entre a y b"""
    x = min(1, max(0, (t - a) / (b - a)))
    return x * x * x * (x * (6 * x - 15) + 10)


def frena(t, a, b, p=3):
    """arranca rapido y frena al llegar a b"""
    x = min(1, max(0, (t - a) / (b - a)))
    return 1 - (1 - x) ** p


def ob(n):
    return bpy.data.objects[n]


def verts(o, v=None):
    if v is None:
        a = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get('co', a)
        return a.reshape(-1, 3)
    o.data.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    o.data.update()


class Camara:
    """gira y acerca la camara aprobada alrededor de un punto; en (0, 1) queda como el fotograma aprobado"""

    def __init__(self, pivote, eje, foco):
        self.o = bpy.context.scene.camera
        self.m, self.p, self.e, self.f = self.o.matrix_world.copy(), Vector(pivote), Vector(eje), Vector(foco)

    def pon(self, ang=0., d=1., mueve=None):
        q = Quaternion(self.e, math.radians(ang))
        rel = q @ ((self.m.translation - self.p) * d)
        c = self.p + rel + (mueve or Vector())
        self.o.matrix_world = Matrix.Translation(c) @ (q @ self.m.to_quaternion()).to_matrix().to_4x4()
        self.o.data.dof.focus_distance = max(.001, (self.f - c).length)
        self.o.data.dof.keyframe_insert('focus_distance')


class Hilos:
    def __init__(self, curvas, mat, lados=16):
        self.c, self.n = curvas, lados
        self.o = E.tubos('hilos', curvas, mat, lados)

    def pon(self, desde_k, hasta_k, t):
        """solo tiene grosor el tramo [desde_k, hasta_k]; el pulso corre hacia la bola"""
        V = []
        a = np.linspace(0, 2 * math.pi, self.n + 1)[None, :, None]
        for i, (p, r) in enumerate(self.c):
            k = np.linspace(0, 1, len(p))
            m = np.clip((hasta_k - k) * 9, 0, 1) * np.clip((k - desde_k) * 9, 0, 1)
            m = np.sqrt(m) * (1 + .35 * np.sin(k * 34 - t * 16 + i))
            q = p + (.045 * np.sin(k * 11 - t * 7 + i * 1.7) * np.sin(k * math.pi))[:, None] * np.array([.6, -.5, .62])
            g = np.gradient(q, axis=0)
            g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
            u = np.cross(g, [.31, .52, .79])
            u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
            w = np.cross(g, u)
            V.append((q[:, None] + (u[:, None] * np.cos(a) + w[:, None] * np.sin(a) * .55) * (np.maximum(r * m, 1e-5))[:, None, None]).reshape(-1, 3))
        verts(self.o, np.concatenate(V))


class Gotas:
    """grupo de gotas: cada una se mueve entera"""

    def __init__(self, o, centro, por_gota=162):
        self.o, self.b, self.n = o, np.array(centro, np.float32), por_gota
        v = verts(o).reshape(-1, por_gota, 3)
        self.c = v.mean(1)
        self.v = v - self.c[:, None]
        self.r = np.random.default_rng(3).uniform(.75, 1.25, len(v)).astype(np.float32)

    def pon(self, lejos, tam):
        """lejos y tam pueden ser numeros o vectores por gota"""
        l, s = np.broadcast_to(lejos, len(self.c)), np.broadcast_to(tam, len(self.c))
        c = self.b + (self.c - self.b) * l[:, None]
        verts(self.o, (c[:, None] + self.v * np.maximum(s, 1e-4)[:, None, None]).reshape(-1, 3))


def capta_hilos(constructor):
    """construye la escena cambiando los tubos fijos por tubos animables"""
    caja, orig = {}, E.tubos

    def nuevo(nombre, curvas, mat, lados=14):
        E.tubos = orig
        caja['h'] = Hilos(curvas, mat)
        E.tubos = nuevo
        return caja['h'].o
    E.tubos = nuevo
    try:
        constructor()
    finally:
        E.tubos = orig
    return caja['h']


def gira(o, eje, grados, base=None):
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Quaternion(Vector(eje), math.radians(grados)) @ (base or Quaternion())
    o.keyframe_insert('rotation_quaternion')


def escala(o, s):
    o.scale = (s, s, s)
    o.keyframe_insert('scale')


def lugar(o, p):
    o.location = p
    o.keyframe_insert('location')


# ------------------------------------------------ cada plano devuelve pose(t)
def p1():
    E.e1()
    b, u = ob('bola').location.copy(), marco(24, -48)[0]
    c = Camara(b, u, b)

    def pose(t):
        k = frena(t, -.25, 1.66)
        c.pon(-16 * (1 - k) + 2.5 * s01(t, 1.5, 3), 1 + 1.3 * (1 - k) - .04 * s01(t, 1.5, 3))
        gira(ob('bola'), u, 14 * t)
    return pose


def p2a():
    h = capta_hilos(E.e2)
    b = ob('bola').location.copy()
    c, g = Camara(pos(8, -36, 6), (0, 0, 1), b), Gotas(ob('gotas'), b)

    def pose(t):
        k = frena(t, 2.05, 2.95, 2)
        c.pon(-9 + 10 * s01(t, 1.8, 3.6), 1.05 - .10 * s01(t, 2, 3.5))
        h.pon(-.2, 1.15 * k, t)
        g.pon(.55 + .45 * k, .1 + .9 * k)
        escala(ob('bola'), .18 + .82 * frena(t, 2.35, 3.3, 2))
    return pose


def p2b():
    la, lo = 72, -40
    E.mundo(.35)
    E.tierra(img='tierra_mojada.jpg', nivel=0)
    E.atmosfera(1.1)
    b = pos(la, lo, R + 3.3)
    E.esfera('bola', BOLA * .92, E.mat_bola(BOLA), 300, .02, 8, 3., b, 5)
    n = E.Nodos('hielo')
    s = n('BsdfPrincipled', Roughness=.22, IOR=1.31)
    s.inputs['Base Color'].default_value = (.72, .88, .96, 1)
    s.inputs['Transmission Weight'].default_value = .45
    s.inputs['Subsurface Weight'].default_value = .5
    s.inputs['Subsurface Radius'].default_value = (.3, .7, 1.)
    s.inputs['Subsurface Scale'].default_value = .06
    g0, z = n('TexCoord'), n('TexNoise', Scale=14., Detail=9.)
    n.une(g0, z, 3, 0)
    bu = n('Bump', Strength=.45, Distance=.02)
    n.une(z, bu, 0, 'Height')
    n.une(bu, s, 0, 'Normal')
    n.une(s, n.out)
    # bloques: puntos al azar en una caja, envueltos (aristas vivas)
    import bmesh
    g = np.random.default_rng(8)
    B, i = [], 0
    while len(B) < 230:
        a, o = g.uniform(62, 82), g.uniform(-58, -24)
        if E.altura(a, o) > 300:
            B.append((np.array(pos(a, o, R)), .035 + .20 * g.random() ** 3))
    V, C, dueno, base = [], [], [], 0
    for i, (p, r) in enumerate(B):
        bm = bmesh.new()
        for q in g.uniform(-1, 1, (15, 3)) * [1, .75, .6] * r:
            bm.verts.new(q)
        res = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[x for x in res['geom_interior'] if isinstance(x, bmesh.types.BMVert)], context='VERTS')
        bm.verts.index_update()
        bm.faces.ensure_lookup_table()
        V.append(np.array([x.co for x in bm.verts], np.float32))
        C.append(np.array([[x.index for x in f.verts] for f in bm.faces if len(f.verts) == 3]) + base)
        dueno.append(np.full(len(bm.verts), i))
        base += len(bm.verts)
        bm.free()
    V, dueno = np.concatenate(V), np.concatenate(dueno)
    P = np.stack([x[0] for x in B])
    hielo = E.malla('hielo', V + P[dueno], np.concatenate(C), n.m, liso=False)
    sale, bb, up = g.uniform(3.15, 3.75, len(B)), np.array(b), np.array(marco(la, lo)[0])
    eje = g.normal(size=(len(B), 3))
    eje /= np.linalg.norm(eje, axis=1, keepdims=True)
    E.sol(desde(Vector(), la, lo, .6, .9, -.4), 5)
    E.panel(desde(b, la, lo, 2, -5, 1), b, 4, 700)
    u = marco(la, lo)[0]
    E.camara(desde(b, la, lo, .5, 3.2, -9.4), desde(b, la, lo, -1.1, 0, 0), 46, desde(b, la, lo, -.9, .2, -1), .012, u)
    c = Camara(b, u, desde(b, la, lo, -.9, .2, -1))

    def pose(t):
        c.pon(-8 + 14 * s01(t, 2.9, 4.8), 1.12 - .14 * s01(t, 3.1, 4.6))
        k = np.clip((t - sale) / .85, 0, 1)
        k = (k * k * (3 - 2 * k))[:, None]
        q = P * (1 - k) + bb * k + np.sin(k * math.pi) * up * .5
        a = (k * 3.)[dueno]
        e = eje[dueno]
        v = V * np.cos(a) + np.cross(e, V) * np.sin(a) + e * (e * V).sum(1, keepdims=True) * (1 - np.cos(a))
        verts(hielo, v * (1 - .75 * np.clip(k * 3 - 2, 0, 1))[dueno] + q[dueno])
        escala(ob('bola'), .84 + .16 * s01(t, 3.3, 4.4))
    return pose


def p2c():
    la, lo = -8, 130
    E.mundo(.35)
    E.tierra()
    E.atmosfera(1.1)
    b = pos(la, lo, R + 3.0)
    E.esfera('bola', BOLA, E.mat_bola(BOLA), 320, .02, 12, 3.4, b, 5)
    q, r = E.salpicadura(b, BOLA, 620, 1.1, 5.2, .008, .085, 9)
    gg = E.gotas('gotas', q, r, E.mat_agua(.15, denso=.3, f=5))
    E.sol(desde(Vector(), la, lo, .6, .9, .35), 5)
    E.panel(desde(b, la, lo, 2, -5, -1), b, 4, 700)
    u = marco(la, lo)[0]
    E.camara(desde(b, la, lo, 1.2, 2.2, -8.8), desde(b, la, lo, -.35, 0, 0), 48, b, .022, u)
    c, g = Camara(b, u, b), Gotas(gg, b)

    def pose(t):
        c.pon(12 - 20 * s01(t, 4, 6), 1.1 - .2 * s01(t, 4.2, 5.6))
        k = np.clip((t - 4.25) * g.r / 1.05, 0, 1)
        k = k * k
        g.pon(1.25 * (1 - k) + .12, 1 - .9 * np.clip(k * 6 - 5, 0, 1))
        escala(ob('bola'), .95 + .05 * s01(t, 4.6, 5.4) + .012 * math.sin(t * 13))
        gira(ob('bola'), u, 12 * t)
    return pose


def p3():
    E.e3()
    c = Camara((.4, 14, 1.5), (0, 0, 1), (.3, 9, 0))
    ch = ob('charco')

    def pose(t):
        c.pon(-3 + 5 * s01(t, 5, 9), 1.27 - .47 * s01(t, 5.0, 8.9))
        s = 1.25 - 1.18 * s01(t, 5.9, 7.95)
        ch.scale = (s, s, 1)
        ch.location = (.5 * (1 - s), 13 * (1 - s), 0)
        ch.keyframe_insert('scale')
        ch.keyframe_insert('location')
    return pose


def p4():
    h = capta_hilos(E.e4)
    b, u = ob('bola').location.copy(), marco(8, 72)[0]
    c, g = Camara(b, u, b), Gotas(ob('gotas'), b)

    def pose(t):
        c.pon(-22 * (1 - frena(t, 7.9, 9.6, 2)) + 4 * s01(t, 9.3, 11), .84 + .16 * s01(t, 8.2, 9.7) + .05 * s01(t, 9.5, 11))
        h.pon(-.15 + 1.3 * s01(t, 8.0, 9.5), 1.2, t)
        g.pon(1.35 - .75 * s01(t, 8.2, 9.7), 1 - s01(t, 9.0, 9.75))
        rebote = .05 * math.exp(-5 * max(0, t - 9.5)) * math.sin(max(0, t - 9.5) * 17)
        escala(ob('bola'), .88 + .12 * s01(t, 8.2, 9.55) + rebote)
        gira(ob('bola'), u, 12 * t)
    return pose


def p5():
    E.e5()
    ycor, ri = -.45, E.LUNA * .93
    ra, zt = ri * .996, ri * .72
    c = Camara((0, 0, .75), (0, 0, 1), (0, ycor, .6))
    s = ob('agua')
    # esfera completa sin aplanar
    lon, lat = np.meshgrid(np.linspace(-math.pi, math.pi, 601), np.linspace(-math.pi / 2, math.pi / 2, 301))
    co = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1).reshape(-1, 3) * ra
    co[:, 1] = np.maximum(co[:, 1], ycor + .02)
    bola, b0 = ob('bola'), ob('bola').location.copy()
    g = Gotas(ob('gotas'), (-.1, -.1, zt + .25))
    caidas = [10.62, 10.92, 11.22, 11.52]
    dura = .42

    def pose(t):
        c.pon(-7 + 11 * s01(t, 10, 13.4), 1.10 - .12 * s01(t, 10.2, 12.4))
        n = -ra * .97 + (zt + ra * .97) * np.mean([s01(t, q + dura * .7, q + dura + .25) for q in caidas])
        ola = .05 * math.exp(-1.6 * max(0, t - 11.9)) * np.sin(co[:, 0] * 3.2 + t * 11) + .02 * np.sin(co[:, 1] * 5 - t * 6)
        v = co.copy()
        # por encima del nivel, los puntos se recogen en la superficie
        alto = v[:, 2] > n + ola
        rad = np.sqrt(max(1e-4, ra * ra - n * n))
        rho = np.linalg.norm(v[:, :2], axis=1) + 1e-6
        v[alto, :2] *= np.minimum(1, rad / rho[alto])[:, None]
        v[alto, 2] = (n + ola)[alto]
        v[:, 1] = np.maximum(v[:, 1], ycor + .02)
        verts(s, v)
        # la bola cae por delante del corte y se funde con el agua
        viva = [q for q in caidas if q <= t < q + dura]
        if viva:
            x = (t - viva[0]) / dura
            p = Vector((-.5 * (1 - x), -1.9 + 1.0 * x ** 3, 5.4 - (5.4 - max(n, -1.6)) * x * x))
            lugar(bola, p)
            escala(bola, 1 - .98 * s01(x, .72, 1))
        elif t < 12.05:
            lugar(bola, Vector((-.5, -1.9, 5.4)))
            escala(bola, .001 if t > caidas[0] else 1)
        else:
            lugar(bola, b0 + Vector((0, 0, .06 * math.sin(t * 3))))
            escala(bola, frena(t, 12.05, 12.35))
        k = s01(t, 11.75, 12.1)
        g.pon(.3 + 1.1 * k, k * (1 - s01(t, 12.2, 12.8)))
    return pose


def p6():
    E.e6()
    u = marco(24, -48)[0]
    a, d = ob('oceano'), ob('dulce')
    b, q0 = a.location.copy(), a.rotation_quaternion.copy()
    c = Camara(b, u, b)

    def pose(t):
        c.pon(24 - 30 * s01(t, 12.4, 15.6), 1.08 - .16 * s01(t, 12.8, 15.1))
        l = .17 * s01(t, 13.25, 14.2) + .03 * s01(t, 14.5, 14.9)
        lugar(d, b + u * (l - .10))
        gira(a, u, 9 * (t - 13), q0)
        gira(d, u, -14 * (t - 13), q0)
        escala(a, 1 + .035 * s01(t, 14.55, 14.85) - .02 * s01(t, 14.85, 15.3))
    return pose


def p7():
    E.e7()
    b, (u, e, n) = pos(LAT - 6, LON + 4, R + 5.2), marco(LAT, LON)
    E.esfera('bola', BOLA, E.mat_bola(BOLA), 280, .012, 4, 3.2, b, 5)
    suelo = pos(LAT, LON, R)
    c, g = Camara(suelo, u, b + u * .8), Gotas(ob('gotas'), b)

    def pose(t):
        k = s01(t, 15.7, 18.1)
        c.pon(-10 + 14 * s01(t, 15, 18.2), 1.12 - .62 * k)
        x = frena(t, 15.42, 17.3, 3)
        g.pon((.15 + 1.35 * x) * g.r, s01(t, 15.40, 15.62) * (1 - s01(t, 16.5, 17.5)))
        r = s01(t, 15.42, 15.68)
        escala(ob('bola'), max(.001, (1 + .10 * s01(t, 15.3, 15.45)) * (1 - r)))
        # el foco pasa de las gotas al suelo
        f = s01(t, 16.2, 17.2)
        c.f = (b + u * .8) * (1 - f) + suelo * f
    return pose


def p8():
    E.e8()
    u, e, n = marco(LAT, LON)
    o = ob('gota')
    g = o.location.copy()
    c = Camara(g, u, g)

    def pose(t):
        k = s01(t, 17.5, 19.45)
        c.pon(22 * (1 - k) - 3 * s01(t, 19.4, 21), 1 + 2.2 * (1 - k) ** 1.4 - .05 * s01(t, 19.4, 20.6))
        x = max(0, t - 19.3)
        escala(o, s01(t, 18.9, 19.36) * (1 + .22 * math.exp(-7 * x) * math.sin(x * 26)) + .001)
    return pose


def p9():
    E.e9()
    u = marco(LAT, LON)[0]
    g = ob('gota').location.copy()
    c = Camara(g, u, g)

    def pose(t):
        c.pon(-20 + 26 * s01(t, 19.4, 22.2), 1.10 - .12 * s01(t, 19.8, 21.6))
        gira(ob('gota'), u, 10 * t)
    return pose


def p10a():
    E.e10()
    u = marco(LAT, LON)[0]
    g = ob('gota').location.copy()
    c = Camara(g, u, g)

    def pose(t):
        c.pon(3 - 5 * s01(t, 21.4, 23.8), 1.75 - 1.0 * s01(t, 21.3, 23.9))
        gira(ob('gota'), u, 10 * t)
    return pose


def p10b():
    E.e9()
    u = marco(LAT, LON)[0]
    g = ob('gota').location.copy()
    c = Camara(g, u, g)

    def pose(t):
        c.pon(112 + 16 * s01(t, 23, 25.4), 1.0 - .30 * s01(t, 23.1, 24.6))
        gira(ob('gota'), u, 10 * t)
    return pose


def p11():
    E.e11()
    u, e, n = marco(LAT, LON)
    g, b = ob('gota').location.copy(), ob('bola').location.copy()
    c = Camara(g, u, g)

    def pose(t):
        s = s01(t, 26.95, 27.75)      # empuje final hacia la bola: enlaza con el segundo 0
        c.pon(-8 + 9 * s01(t, 24.6, 27), .72 + .30 * s01(t, 24.8, 26.7), (n * 1.1 + u * .75) * s)
        c.f = g * (1 - s) + b * s
        gira(ob('bola'), u, 12 * t)
        gira(ob('gota'), u, 10 * t)
    return pose


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    sal, esc, mue, cuales = Path(a[0]), int(a[1]), int(a[2]), a[3]
    paso = int(a[4]) if len(a) > 4 else 1
    sal.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    for nombre, t0, t1 in PLANOS:
        if cuales != 'todos' and nombre not in cuales.split(','):
            continue
        fs = [f for f in range(round(t0 * FPS), round(t1 * FPS))]
        fs = fs[paso // 2::paso] if paso > 1 else fs
        faltan = [f for f in fs if not (sal / f'{f:05}.png').exists()]
        if not faltan:
            continue
        try:
            t = time.time()
            S = E.prepara(esc, mue)
            bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
            S.render.use_motion_blur, S.render.motion_blur_shutter = True, .5
            S.render.use_persistent_data = True
            pose = globals()['p' + nombre]()
            t2 = time.time()
            for f in faltan:
                # claves en el fotograma anterior, actual y siguiente: de ahi sale el desenfoque
                for k in (f - 1, f + 1, f):
                    S.frame_set(k)
                    pose(k / FPS)
                    S.camera.rotation_mode = 'QUATERNION'
                    S.camera.keyframe_insert('location')
                    S.camera.keyframe_insert('rotation_quaternion')
                S.frame_set(f)
                tmp = sal / f'_{f:05}.png'
                S.render.filepath = str(tmp)
                bpy.ops.render.render(write_still=True)
                tmp.replace(sal / f'{f:05}.png')
            print(f'PLANO {nombre}: montaje {t2 - t:.1f}s, {len(faltan)} fotogramas a {(time.time() - t2) / len(faltan):.2f}s', flush=True)
        except Exception:
            print(f'FALLO {nombre}: ' + traceback.format_exc(), flush=True)

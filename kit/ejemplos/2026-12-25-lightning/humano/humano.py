"""Carga al hombre en una escena y le pone pelo hebra por hebra."""
import sys, math
sys.path.insert(0, r'trabajo/rayo')
from base import *
import mathutils
AH = Path(r'trabajo/humano')


def trae(archivo='hombre.blend'):
    with bpy.data.libraries.load(str(AH/archivo)) as (a, b):
        b.objects = a.objects
    d = {}
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o)
        d[o.name.split('.')[-1] if o.name != 'Human' else 'cuerpo'] = o
    return d


def malla_eval(o):
    dep = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dep)
    me = e.to_mesh()
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v)
    n = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('normal', n)
    t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t)
    pesos = {}
    for g in ('scalp', 'ears', 'head'):
        i = o.vertex_groups[g].index
        pesos[g] = np.array([next((x.weight for x in q.groups if x.group == i), 0.) for q in me.vertices], np.float32)
    pesos['labios'] = np.zeros(len(me.vertices), np.float32)
    for q in me.polygons:
        if 'lips' in o.data.materials[q.material_index].name:
            pesos['labios'][list(q.vertices)] = 1
    e.to_mesh_clear()
    return v.reshape(-1, 3), n.reshape(-1, 3), t.reshape(-1, 3), pesos


H_ALA = 1.752


def siembra(v, n, t, masa, cuantos, g):
    a = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) * masa[t].mean(1)
    i = g.choice(len(t), cuantos, p=a / a.sum())
    r = np.sqrt(g.random(cuantos)); s = g.random(cuantos)
    w = np.stack([1 - r, r * (1 - s), r * s], 1)[..., None]
    p, q = (v[t[i]] * w).sum(1), (n[t[i]] * w).sum(1)
    return p, q / np.linalg.norm(q, axis=1, keepdims=True), (masa[t[i]] * w[..., 0]).sum(1)


def curvas(nombre, P, radio, mat):
    """P: hebras x puntos x 3"""
    c = bpy.data.hair_curves.new(nombre)
    c.add_curves([P.shape[1]] * len(P))
    c.position_data.foreach_set('vector', P.astype(np.float32).ravel())
    r = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT')
    r.data.foreach_set('value', np.tile(np.linspace(1, .25, P.shape[1]) * radio, len(P)).astype(np.float32))
    c.materials.append(mat)
    o = bpy.data.objects.new(nombre, c)
    bpy.context.scene.collection.objects.link(o)
    return o


def mat_pelo(mel=.88, rojo=.45, rug=.32):
    n = N('pelo')
    b = n('BsdfHairPrincipled', parametrization='MELANIN')
    for k, x in (('Melanin', mel), ('Melanin Redness', rojo), ('Roughness', rug), ('Radial Roughness', .4), ('Random Color', .25), ('Random Roughness', .2)):
        if k in b.inputs:
            b.inputs[k].default_value = x
    n.u(b, n.out)
    return n.m


def pelo(cuerpo, erizo=0., hebras=70000, semilla=1, gorro=False):
    """corte corto con volumen arriba; erizo 0..1 lo pone de punta"""
    g = np.random.default_rng(semilla)
    v, n, t, w = malla_eval(cuerpo)
    s = w['scalp'] * (1 - np.clip(w['ears'] * 3, 0, 1))
    z1, z0 = v[s > .5, 2].max(), v[s > .5, 2].min()
    yf, yb = v[s > .5, 1].min(), v[s > .5, 1].max()
    if gorro:
        s = s * (v[:, 2] < H_ALA)
    p, q, m = siembra(v, n, t, s, hebras, g)
    alto = np.clip((p[:, 2] - z0) / (z1 - z0), 0, 1)
    arriba = np.clip((alto - .52) / .3, 0, 1) ** 1.2
    frente = 1 - (p[:, 1] - yf) / (yb - yf)
    L = (.009 + .030 * arriba + .024 * arriba * np.clip(frente * 1.6 - .5, 0, 1)) * g.uniform(.75, 1.1, len(p))
    L *= np.clip(m * 1.6, .15, 1)
    # mechones
    k = 1500
    ci = g.integers(0, len(p), k)
    kd = mathutils.kdtree.KDTree(k)
    for i, c in enumerate(ci):
        kd.insert(p[c], i)
    kd.balance()
    me = np.array([kd.find(x)[1] for x in p])
    ruido_m = g.normal(size=(k, 3)) * .30
    peine = np.stack([.75 * np.ones(len(p)), .25 - .75 * np.clip(frente * 1.5 - .3, 0, 1), -.10 * np.ones(len(p))], 1)
    lados = np.stack([0 * alto, .35 + 0 * alto, -.95 + 0 * alto], 1)
    dire = peine * arriba[:, None] + lados * (1 - arriba[:, None]) + ruido_m[me]
    K = 9
    P = np.empty((len(p), K, 3))
    P[:, 0] = p - q * .001
    d = q * (.35 + .55 * arriba[:, None]) * (1 - erizo) + q * 1.2 * erizo + dire * (.8 - .45 * erizo) + g.normal(size=p.shape) * .10
    for i in range(1, K):
        f = i / (K - 1)
        h = d * (1 - .75 * f) + dire * f * 1.6 * (1 - erizo) + g.normal(size=p.shape) * .05
        h = h * (1 - erizo) + (q + ruido_m[me] * .5 + np.array([0, 0, .5])) * erizo * 1.6
        h /= np.linalg.norm(h, axis=1, keepdims=True)
        P[:, i] = P[:, i - 1] + h * (L * (1 + 1.1 * erizo) / (K - 1))[:, None]
    centro = P[ci][me]
    f = (np.linspace(0, 1, K) ** 1.5 * .55)[None, :, None] * arriba[:, None, None]
    P = P * (1 - f) + (centro + (P[:, :1] - centro[:, :1]) * .55) * f
    return curvas('pelo', P, .000045, mat_pelo())


def rot(eje, g):
    return Matrix.Rotation(math.radians(g), 3, Vector(eje))


def marco3(a, b):
    a = Vector(a).normalized()
    b = Vector(b)
    b = (b - a * b.dot(a)).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


class Hombre:
    """mira a -Y; .L esta en +X. D[hueso] = giro en el mundo respecto al reposo; los hijos lo heredan"""

    def __init__(self, p=(0, 0, 0), erizo=0., botas=True, hebras=60000, archivo='hombre.blend', gorro=False, clon=None):
        self.ant = {}
        if clon:
            self._clona(clon, p)
            return
        self.d = trae(archivo)
        self.b, self.rig, self.ropa = self.d['cuerpo'], self.d['rig'], self.d['male_casualsuit06']
        self.p = Vector(p)
        B = self.rig.data.bones
        self.H = {b.name: b.head_local.copy() for b in B}
        self.C = {b.name: b.tail_local.copy() for b in B}
        self.R3 = {b.name: b.matrix_local.to_3x3() for b in B}
        self.orden = []
        def baja(b):
            self.orden.append((b.name, b.parent.name if b.parent else None))
            for c in b.children:
                baja(c)
        for b in B:
            if not b.parent:
                baja(b)
        for q in self.rig.pose.bones:
            q.rotation_mode = 'QUATERNION'
        self._arregla_ropa(botas)
        self.pegados = []
        self.pelos = {}
        for e in (erizo if isinstance(erizo, tuple) else (erizo,)):
            self.pelos[e] = pelo(self.b, e, hebras, gorro=gorro)
            self.pega(self.pelos[e], 'head')
        sb = self.b.modifiers.new('suave', 'SUBSURF')
        sb.levels = sb.render_levels = 1
        self.botas = {}
        if botas:
            with bpy.data.libraries.load(str(T/'rubber_boots'/'rubber_boots.blend')) as (a, b):
                b.objects = ['rubber_boots_l_LOD0', 'rubber_boots_r_LOD0']
            for o, l in zip(b.objects, 'LR'):
                bpy.context.scene.collection.objects.link(o)
                h = self.H['foot.' + l]
                o.scale = (1.55, 1.24, 1.02)
                o.location = (h[0] + (.003 if l == 'L' else -.003), h[1] - .092, 0)
                o.data.materials.clear()
                o.data.materials.append(plano('hule', (.62, .022, .016), .22, 0, .5))
                self.pega(o, 'foot.' + l)
                self.botas[l] = o
        self._piel()
        self.D0()

    def _clona(self, o, p):
        for k in ('H', 'C', 'R3', 'orden', 'sucios', 'marca'):
            setattr(self, k, getattr(o, k))
        self.p, self.d = Vector(p), {}
        def copia(x):
            y = x.copy()
            bpy.context.scene.collection.objects.link(y)
            return y
        self.rig = copia(o.rig)
        for k, x in o.d.items():
            if k == 'rig':
                self.d[k] = self.rig
                continue
            y = self.d[k] = copia(x)
            y.parent = self.rig
            for md in y.modifiers:
                if md.type == 'ARMATURE':
                    md.object = self.rig
        self.b, self.ropa = self.d['cuerpo'], self.d['male_casualsuit06']
        self.pegados = [(copia(x), h, M.copy()) for x, h, M in o.pegados]
        self.pelos, self.botas = {}, {}
        self.D0()

    def tono(self, h=1., s=1., v=1., piel=None):
        self.ropa.color = (h, s, v, 1)
        if piel:
            for k, x in self.d.items():
                if x.type == 'MESH' and x is not self.ropa:
                    x.color = piel

    def ve_pelo(self, e):
        for k, o in self.pelos.items():
            o.hide_render = k != e

    def ik(self, l, punto, codo, pulgar, palma=.085):
        """lleva la palma a un punto (en el marco del cuerpo, sin girar) con el codo hacia 'codo'"""
        s = self.H['upperarm01.' + l]
        a = (self.H['lowerarm01.' + l] - s).length
        b = (self.H['wrist.' + l] - self.H['lowerarm01.' + l]).length
        P = Vector(punto)
        f = (P - s).normalized()
        for _ in range(4):
            q = P - f * palma - s
            d = min(q.length, a + b - .004)
            u = q.normalized()
            x = (a * a - b * b + d * d) / (2 * d)
            h = Vector(codo)
            h = (h - u * h.dot(u)).normalized()
            e = u * x + h * math.sqrt(max(0, a * a - x * x))
            f = (u * d - e).normalized()
        self.apunta(['upperarm01.' + l, 'upperarm02.' + l], e)
        self.antebrazo(l, f, pulgar)

    def pierna(self, l, muslo, rod, abre=5., pie=None, gira=6.):
        """angulos en grados: muslo hacia delante, rodilla doblada hacia atras"""
        s = 1 if l == 'L' else -1
        x = s * math.sin(math.radians(abre))
        a, b = math.radians(muslo), math.radians(muslo - rod)
        self.apunta([f'upperleg01.{l}', f'upperleg02.{l}'], (x, -math.sin(a), -math.cos(a)))
        self.apunta([f'lowerleg01.{l}', f'lowerleg02.{l}'], (x * .6, -math.sin(b) + .03, -math.cos(b)))
        self.D['foot.' + l] = ('abs', rot((0, 0, 1), s * gira) @ rot((1, 0, 0), pie if pie is not None else 0))

    def clave(self):
        r = self.rig
        r.keyframe_insert('location'), r.keyframe_insert('rotation_euler')
        for h in self.D:
            q = r.pose.bones[h]
            v = q.rotation_quaternion
            if h in self.ant and self.ant[h].dot(v) < 0:
                q.rotation_quaternion = -v
            self.ant[h] = q.rotation_quaternion.copy()
            q.keyframe_insert('rotation_quaternion')
        for i, (o, _, _) in enumerate(self.pegados):
            if o.rotation_mode != 'QUATERNION':
                M = o.matrix_world.copy()
                o.rotation_mode = 'QUATERNION'
                o.matrix_world = M
            if i in self.ant and self.ant[i].dot(o.rotation_quaternion) < 0:
                o.rotation_quaternion = -o.rotation_quaternion
            self.ant[i] = o.rotation_quaternion.copy()
            for k in ('location', 'rotation_quaternion', 'scale'):
                o.keyframe_insert(k)

    def marca_plana(self, cam, ancho=.125):
        """proyecta la figura sobre el antebrazo tal como lo ve la camara"""
        ms = [(x, x.show_viewport) for x in self.b.modifiers]
        for x, _ in ms:
            x.show_viewport = x.type == 'ARMATURE'
        bpy.context.view_layer.update()
        e = self.b.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = e.to_mesh()
        q = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', q)
        e.to_mesh_clear()
        for x, v in ms:
            x.show_viewport = v
        M = np.array(self.rig.matrix_world)
        q = q.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        a, z = self.pto('lowerarm01.L'), self.pto('wrist.L')
        eje = (z - a).normalized()
        lado = eje.cross(Vector(cam) - a).normalized()
        r = q - np.array(a)
        x, y = r @ np.array(lado), r @ np.array(eje) / (z - a).length
        lejos = np.linalg.norm(r - np.outer(r @ np.array(eje), np.array(eje)), axis=1) > .075
        u = np.stack([x / ancho + .5, y * .98 + .02], 1).astype(np.float32)
        u[lejos | (y > 1.25) | (y < -.25)] = -5
        lv = np.empty(len(self.b.data.loops), np.int32)
        self.b.data.loops.foreach_get('vertex_index', lv)
        self.b.data.uv_layers['figura'].data.foreach_set('uv', u[lv].ravel())
        self.b.data.update()

    # --- preparacion
    def _arregla_ropa(self, botas):
        im = imagen(AH/'ropa1.png')
        n = self.ropa.data.materials[0].node_tree
        n.nodes['diffuseTexture'].image = im
        for l in list(n.links):
            if l.to_node.name == 'Principled BSDF' and l.to_socket.name == 'Alpha':
                n.links.remove(l)
        n.nodes['Principled BSDF'].inputs['Alpha'].default_value = 1
        n.nodes['Principled BSDF'].inputs['Roughness'].default_value = .85
        tono_objeto(n, True)
        self.sucios = [hollin(n, 9.)]
        self.ropa.shape_key_clear()
        if botas:       # el pantalon por dentro de la bota
            me = self.ropa.data
            for v in me.vertices:
                if v.co.z < .46 and abs(v.co.x) > .03:
                    l = 'L' if v.co.x > 0 else 'R'
                    a, b = self.H['lowerleg01.' + l], self.H['foot.' + l]
                    k = (v.co.z - a.z) / (b.z - a.z)
                    e = a.lerp(b, k)
                    d = Vector((v.co.x - e.x, v.co.y - e.y, 0))
                    f = min(1, max(0, (.46 - v.co.z) / .13))
                    mx = .060 - .018 * f
                    if d.length > mx:
                        d *= (1 - f) + f * mx / d.length
                        v.co.x, v.co.y = e.x + d.x, e.y + d.y

    def _piel(self):
        """hollin, poros y la figura de Lichtenberg en el antebrazo izquierdo"""
        me = self.b.data
        a, z = self.H['lowerarm01.L'], self.H['wrist.L']
        F = marco3(z - a, (0, 0, 1))
        L = (z - a).length
        uv = me.uv_layers.new(name='figura')
        q = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', q)
        q = (q.reshape(-1, 3) - np.array(a)) @ np.array(F)
        ang = np.arctan2(q[:, 2], q[:, 1]) / (2 * math.pi)
        u = np.stack([ang + .5, q[:, 0] / L], 1).astype(np.float32)
        u[(np.hypot(q[:, 1], q[:, 2]) > .09)] = -5
        lv = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', lv)
        uv.data.foreach_set('uv', u[lv].ravel())
        self.marca = []
        for m in me.materials:
            for nd in m.node_tree.nodes:
                if nd.type == 'GROUP':
                    self.sucios.append(hollin(nd.node_tree, 7., self.marca))
                    tono_objeto(nd.node_tree, False)

    def pega(self, o, hueso):
        bpy.context.view_layer.update()
        self.pegados.append((o, hueso, o.matrix_world.copy()))

    # --- pose
    def D0(self):
        self.D = {}
        self.mueve_raiz = Vector()

    def apunta(self, huesos, d, tw=0.):
        """lleva un tramo (lista de huesos) a la direccion d con el giro minimo"""
        r = (self.C[huesos[-1]] - self.H[huesos[0]]).normalized()
        q = Vector(d).normalized()
        M = rot(q, tw) @ r.rotation_difference(q).to_matrix()
        for h in huesos:
            self.D[h] = ('abs', M)

    def antebrazo(self, l, d, pulgar):
        """direccion del antebrazo y hacia donde mira el pulgar"""
        f0 = self.H['wrist.' + l] - self.H['lowerarm01.' + l]
        l0 = self.H['finger2-1.' + l] - self.H['finger5-1.' + l]
        M = marco3(d, pulgar) @ marco3(f0, l0).transposed()
        r = f0.normalized().rotation_difference(Vector(d).normalized()).to_matrix()
        m = r.to_quaternion().slerp(M.to_quaternion(), .5).to_matrix()
        self.D['lowerarm01.' + l], self.D['lowerarm02.' + l] = ('abs', m), ('abs', M)

    def rel(self, h, *giros):
        M = Matrix.Identity(3)
        for e, g in giros:
            M = M @ rot(e, g)
        self.D[h] = ('rel', M)

    def espalda(self, x=0, y=0, z=0):
        for i in range(1, 5):
            self.rel(f'spine0{i}', ((1, 0, 0), x / 4), ((0, 1, 0), y / 4), ((0, 0, 1), z / 4))

    def cabeza(self, x=0, y=0, z=0):
        for h in ('neck01', 'neck02', 'neck03', 'head'):
            self.rel(h, ((1, 0, 0), x / 4), ((0, 1, 0), y / 4), ((0, 0, 1), z / 4))

    def mano(self, l, k=.25, abre=0.):
        """k: 0 estirada, 1 puno"""
        lat = (self.H['finger2-1.' + l] - self.H['finger5-1.' + l]).normalized()
        s = 1 if l == 'L' else -1
        for f in range(2, 6):
            for i, g in enumerate((78, 92, 60), 1):
                self.rel(f'finger{f}-{i}.{l}', (lat, -s * g * k * (.9 + .05 * f)), ((0, 0, 1), s * abre * (f - 3.5) * (i == 1)))
        dr = (self.C[f'finger2-3.{l}'] - self.H[f'finger2-1.{l}']).normalized()
        for i, g in enumerate((25, 32, 45), 1):
            self.rel(f'finger1-{i}.{l}', (dr, -s * g * k * 1.1), (lat, -s * g * k * .55))

    def cara(self, **k):
        for o in self.d.values():
            if o.type == 'MESH' and o.data.shape_keys:
                for kb in o.data.shape_keys.key_blocks:
                    n = kb.name
                    if n.startswith('$') or n == 'Basis':
                        continue
                    base_ = n[:-4] if n.endswith('Left') else n[:-5] if n.endswith('Right') else n
                    kb.value = k.get(n, k.get(base_, 0.))

    def aplica(self, clave=False, suelo=True):
        W = {}
        for h, pa in self.orden:
            P = W[pa] if pa else Matrix.Identity(3)
            t = self.D.get(h)
            W[h] = P if t is None else t[1] if t[0] == 'abs' else P @ t[1]
            r = self.R3[h]
            self.rig.pose.bones[h].rotation_quaternion = (r.transposed() @ P.transposed() @ W[h] @ r).to_quaternion()
        self.rig.location = self.p + self.mueve_raiz
        bpy.context.view_layer.update()
        if suelo:       # el pie mas bajo toca el suelo
            z = min(self.pto('foot.' + l).z - self.H['foot.' + l].z for l in 'LR')
            self.rig.location.z -= z - self.p.z - self.mueve_raiz.z
            bpy.context.view_layer.update()
        for o, h, M in self.pegados:
            o.matrix_world = self.mat(h) @ M
        self.W = W

    def mat(self, h):
        return self.rig.matrix_world @ self.rig.pose.bones[h].matrix @ self.rig.data.bones[h].matrix_local.inverted()

    def pto(self, h, cola=False):
        q = self.rig.pose.bones[h]
        return self.rig.matrix_world @ (q.tail if cola else q.head)

    def ensucia(self, k, piel=None):
        for i, s in enumerate(self.sucios):
            s.outputs[0].default_value = k if i == 0 or piel is None else piel

    def marca_hacia(self, cam):
        """gira la figura para que quede del lado del antebrazo que ve la camara"""
        a, z = self.H['lowerarm01.L'], self.H['wrist.L']
        F = marco3(z - a, (0, 0, 1))
        d = []
        for h in ('lowerarm01.L', 'lowerarm02.L'):
            v = F.transposed() @ self.W[h].transposed() @ (Vector(cam) - self.pto('lowerarm02.L'))
            d.append(math.atan2(v.z, v.y) / (2 * math.pi))
        d[1] = d[0] + (d[1] - d[0] + .5) % 1 - .5
        uv = self.b.data.uv_layers['figura'].data
        q = np.empty(len(uv) * 2, np.float32)
        uv.foreach_get('uv', q)
        q = q.reshape(-1, 2)
        ok = q[:, 1] > -4
        q[ok, 0] = (q[ok, 0] - d[0] - (d[1] - d[0]) * np.clip((q[ok, 1] - .25) / .5, 0, 1)) % 1
        t = q.reshape(-1, 4, 2)         # caras de 4: sin saltos en la costura
        salto = np.ptp(t[..., 0], axis=1) > .5
        t[salto, :, 0] = np.where(t[salto, :, 0] < .5, t[salto, :, 0] + 1, t[salto, :, 0])
        print('MARCA', d, len(q) % 4)
        uv.foreach_set('uv', q.ravel())

    def marca_k(self, k):
        for s in self.marca:
            s.outputs[0].default_value = k

    def en_puno(self, l):
        """centro de la palma cerrada y eje pulgar-menique"""
        a, b, w = self.pto('finger2-1.' + l), self.pto('finger5-1.' + l), self.pto('wrist.' + l)
        lat = (a - b).normalized()
        c = (self.pto('finger3-2.' + l) + self.pto('finger4-2.' + l) + self.pto('finger3-3.' + l, True) + self.pto('finger4-3.' + l, True) + self.pto('finger3-1.' + l) + self.pto('finger4-1.' + l)) / 6
        return c, lat


def tono_objeto(arbol, camiseta):
    """color del objeto = (tono, saturacion, valor); 1,1,1 no cambia nada"""
    ns, lk = arbol.nodes, arbol.links
    if arbol.get('tono'):       # varios materiales comparten el mismo grupo
        return
    arbol['tono'] = 1
    for p in [n for n in ns if n.type == 'BSDF_PRINCIPLED']:
        s = p.inputs['Base Color']
        if not s.links:
            continue
        oi, se, hs, mu = ns.new('ShaderNodeObjectInfo'), ns.new('ShaderNodeSeparateColor'), ns.new('ShaderNodeHueSaturation'), ns.new('ShaderNodeMath')
        lk.new(oi.outputs['Color'], se.inputs[0])
        mu.operation = 'MULTIPLY'
        mu.inputs[1].default_value = .5
        if camiseta:        # la piel nunca cambia de tono, solo de claridad
            lk.new(se.outputs[0], mu.inputs[0]), lk.new(mu.outputs[0], hs.inputs['Hue'])
        lk.new(se.outputs[1], hs.inputs['Saturation']), lk.new(se.outputs[2], hs.inputs['Value'])
        lk.new(s.links[0].from_socket, hs.inputs['Color'])
        if camiseta:
            tc, sx, gt = ns.new('ShaderNodeTexCoord'), ns.new('ShaderNodeSeparateXYZ'), ns.new('ShaderNodeMath')
            gt.operation = 'GREATER_THAN'
            gt.inputs[1].default_value = .59
            lk.new(tc.outputs['UV'], sx.inputs[0]), lk.new(sx.outputs[1], gt.inputs[0]), lk.new(gt.outputs[0], hs.inputs['Fac'])
        lk.new(hs.outputs[0], s)


def hollin(arbol, esc, marca=None):
    """mete manchas de hollin (y poros y la figura) justo antes del color del Principled"""
    ns, lk = arbol.nodes, arbol.links
    v = ns.new('ShaderNodeValue')
    v.outputs[0].default_value = 0
    tc, z, mr, mu = ns.new('ShaderNodeTexCoord'), ns.new('ShaderNodeTexNoise'), ns.new('ShaderNodeMapRange'), ns.new('ShaderNodeMath')
    z.inputs['Scale'].default_value, z.inputs['Detail'].default_value, z.inputs['Roughness'].default_value = esc, 9, .66
    lk.new(tc.outputs['Object'], z.inputs['Vector'])
    lk.new(z.outputs[0], mr.inputs[0])
    mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[4].default_value = .42, .66, .88
    mu.operation = 'MULTIPLY'
    lk.new(mr.outputs[0], mu.inputs[0]), lk.new(v.outputs[0], mu.inputs[1])
    if marca is not None:
        uv, im, se, kv = ns.new('ShaderNodeUVMap'), ns.new('ShaderNodeTexImage'), ns.new('ShaderNodeSeparateColor'), ns.new('ShaderNodeValue')
        uv.uv_map, im.image, im.extension = 'figura', imagen(AH/'helecho.png', True), 'CLIP'
        kv.outputs[0].default_value = 0
        me, mm = ns.new('ShaderNodeMath'), ns.new('ShaderNodeMath')
        me.operation, mm.operation = 'LESS_THAN', 'MULTIPLY'
        lk.new(uv.outputs[0], im.inputs[0]), lk.new(im.outputs[0], se.inputs[0])
        lk.new(se.outputs[1], me.inputs[0]), lk.new(kv.outputs[0], me.inputs[1])
        lk.new(se.outputs[0], mm.inputs[0]), lk.new(me.outputs[0], mm.inputs[1])
        marca.append(kv)
    for p in [n for n in ns if n.type == 'BSDF_PRINCIPLED']:
        s = p.inputs['Base Color']
        def capa(fac, col):
            x = ns.new('ShaderNodeMix')
            x.data_type = 'RGBA'
            lk.new(fac, x.inputs[0])
            if s.links:
                lk.new(s.links[0].from_socket, x.inputs[6])
            else:
                x.inputs[6].default_value = s.default_value
            x.inputs[7].default_value = col
            lk.new(x.outputs[2], s)
        if marca is not None:
            po, bu = ns.new('ShaderNodeTexNoise'), ns.new('ShaderNodeBump')
            po.inputs['Scale'].default_value, po.inputs['Detail'].default_value = 1100, 3
            bu.inputs['Strength'].default_value, bu.inputs['Distance'].default_value = .16, .0003
            lk.new(tc.outputs['Object'], po.inputs['Vector']), lk.new(po.outputs[0], bu.inputs['Height'])
            q = p.inputs['Normal']
            if q.links:
                lk.new(q.links[0].from_socket, bu.inputs['Normal'])
            lk.new(bu.outputs[0], q)
        capa(mu.outputs[0], (.016, .013, .011, 1))
        if marca is not None:
            capa(mm.outputs[0], (.40, .055, .045, 1))
    return v


def barba(cuerpo, H, hebras=42000):
    """barba de dos dias"""
    g = np.random.default_rng(4)
    v, n, t, w = malla_eval(cuerpo)
    zo = H['eye.L'].z                      # altura de los ojos
    zm = (H['jaw'].z + 1.572) / 2          # referencia de la mandibula
    x, y, z = v.T
    lado = np.clip(np.abs(x) / .07, 0, 1)
    tope = zo - .050 + .036 * lado ** 3
    m = np.clip((tope - z) / .012, 0, 1) * np.clip((z - (zo - .150)) / .02, 0, 1) * (y < -.035) * (w['head'] > .3) * (w['ears'] < .1)
    m = m * (w['labios'] < .5)
    m = m.astype(np.float32)
    m[y > -.06] *= .7
    p, q, _ = siembra(v, n, t, m + 1e-9, hebras, g)
    d = q * .8 + np.array([0, -.1, -.7]) + g.normal(size=p.shape) * .25
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    L = g.uniform(.0014, .0034, len(p))[:, None]
    P = np.stack([p, p + d * L * .5, p + d * L], 1)
    return curvas('barba', P, .00005, mat_pelo(.93, .35))

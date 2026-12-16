"""Main humaine droite a l'echelle reelle (m) : squelette articule par des empties, os tournes (profils),
cartilages, ligaments, muscles, tendons (courbes accrochees), poulies, arteres, nerfs, coussinets, peau (metaballs), ongles.
Repere local : poignet a l'origine, doigts vers +y, dos de la main vers +z, pouce vers -x."""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
from commun import *
R = math.radians
TAU = 2 * math.pi

def P(m):
    return m.node_tree.nodes["Principled BSDF"]

def _co(N, L, echelle=1.0):
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (echelle,) * 3
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp
def mat_os():
    """os reel : ivoire jaunatre, poreux, legerement brillant (perioste humide)"""
    m = mat("Os", (0.80, 0.72, 0.58), 0.45)
    b = P(m); N, L = m.node_tree.nodes, m.node_tree.links
    b.inputs["Subsurface Weight"].default_value = 0.25; b.inputs["Subsurface Radius"].default_value = (1.0, 0.6, 0.35)
    try: b.inputs["Subsurface Scale"].default_value = 0.002
    except Exception: pass
    b.inputs["Coat Weight"].default_value = 0.25; b.inputs["Coat Roughness"].default_value = 0.2
    co = _co(N, L)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 350.0; nz.inputs["Detail"].default_value = 8; L.new(co.outputs[0], nz.inputs["Vector"])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 40.0; nz2.inputs["Detail"].default_value = 4; L.new(co.outputs[0], nz2.inputs["Vector"])
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 1400.0; L.new(co.outputs[0], vo.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.62, 0.52, 0.38, 1); cr.color_ramp.elements[1].color = (0.86, 0.80, 0.68, 1)
    L.new(nz2.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    mx = N.new("ShaderNodeMath"); mx.operation = "ADD"; L.new(nz.outputs["Fac"], mx.inputs[0]); L.new(vo.outputs["Distance"], mx.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.00015
    L.new(mx.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
def mat_fibres(nom, rgb, rgb2, rough=0.3, coat=0.7, echelle=2500.0, sss=0.3):
    """muscle / tendon : fibres paralleles le long de y + surface humide"""
    m = mat(nom, rgb, rough)
    b = P(m); N, L = m.node_tree.nodes, m.node_tree.links
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.05
    b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (1.0, 0.25, 0.15)
    try: b.inputs["Subsurface Scale"].default_value = 0.003
    except Exception: pass
    co = _co(N, L)
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(co.outputs[0], sep.inputs[0])
    cmb = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs[0], cmb.inputs[0]); L.new(sep.outputs[2], cmb.inputs[2])
    ec = N.new("ShaderNodeMath"); ec.operation = "MULTIPLY"; ec.inputs[1].default_value = 0.03; L.new(sep.outputs[1], ec.inputs[0]); L.new(ec.outputs[0], cmb.inputs[1])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = echelle; nz.inputs["Detail"].default_value = 6; L.new(cmb.outputs[0], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (*rgb2, 1); cr.color_ramp.elements[1].color = (*rgb, 1)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4; bp.inputs["Distance"].default_value = 0.0002
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
def mat_peau():
    """peau : diffusion sous-cutanee realiste (rouge profond), pores, micro-plis croises, rougeur variable"""
    m = mat("Peau", (0.66, 0.4, 0.29), 0.45)
    b = P(m); N, L = m.node_tree.nodes, m.node_tree.links
    b.inputs["Subsurface Weight"].default_value = 0.7
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.3, 0.15)
    try: b.inputs["Subsurface Scale"].default_value = 0.004
    except Exception: pass
    try: b.inputs["Subsurface Method"]; b.subsurface_method = "RANDOM_WALK_SKIN"
    except Exception: pass
    b.inputs["Coat Weight"].default_value = 0.12; b.inputs["Coat Roughness"].default_value = 0.3
    b.inputs["Specular IOR Level"].default_value = 0.45
    try: b.inputs["Sheen Weight"].default_value = 0.08
    except Exception: pass
    co = _co(N, L)
    # teinte : marbrure (veines, rougeurs)
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 35.0; n1.inputs["Detail"].default_value = 6; L.new(co.outputs[0], n1.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.55, 0.28, 0.2, 1); e[1].position = 0.7; e[1].color = (0.72, 0.46, 0.34, 1)
    L.new(n1.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    # pores + micro-plis (2 bandes croisees)
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 2200.0; L.new(co.outputs[0], vo.inputs["Vector"])
    pores = N.new("ShaderNodeMath"); pores.operation = "POWER"; pores.inputs[1].default_value = 0.35; L.new(vo.outputs["Distance"], pores.inputs[0])
    plis = None
    for ang in (35, -40):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(ang)); L.new(co.outputs[0], mp.inputs["Vector"])
        wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 900.0; wv.inputs["Distortion"].default_value = 6.0
        wv.inputs["Detail"].default_value = 3; L.new(mp.outputs[0], wv.inputs["Vector"])
        if plis is None: plis = wv
        else:
            mn = N.new("ShaderNodeMath"); mn.operation = "MINIMUM"; L.new(plis.outputs[0], mn.inputs[0]); L.new(wv.outputs[0], mn.inputs[1]); plis = mn
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 4000.0; L.new(co.outputs[0], n2.inputs["Vector"])
    h = N.new("ShaderNodeMath"); h.operation = "MULTIPLY_ADD"; h.inputs[1].default_value = 0.5
    L.new(plis.outputs[0], h.inputs[0]); L.new(pores.outputs[0], h.inputs[2])
    h2 = N.new("ShaderNodeMath"); h2.operation = "MULTIPLY_ADD"; h2.inputs[1].default_value = 0.3
    L.new(n2.outputs["Fac"], h2.inputs[0]); L.new(h.outputs[0], h2.inputs[2])
    rg = N.new("ShaderNodeMapRange"); rg.inputs["To Min"].default_value = 0.38; rg.inputs["To Max"].default_value = 0.6
    L.new(n2.outputs["Fac"], rg.inputs["Value"]); L.new(rg.outputs["Result"], b.inputs["Roughness"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.00008
    L.new(h2.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

# ------------------------------------------------------------------ geometrie
def tourne(nom, profil, m, parent=None, segs=20, ecrase=1.0):
    """solide de revolution le long de +y : profil = [(y, rayon)]"""
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); rows = []
    for (y, r) in profil:
        rows.append([bm.verts.new((r * math.cos(TAU * k / segs), y, r * ecrase * math.sin(TAU * k / segs))) for k in range(segs)])
    for i in range(len(rows) - 1):
        for k in range(segs):
            bm.faces.new([rows[i][k], rows[i][(k + 1) % segs], rows[i + 1][(k + 1) % segs], rows[i + 1][k]])
    bm.faces.new(list(reversed(rows[0]))); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent)
    sd = ob.modifiers.new("sub", "SUBSURF"); sd.levels = 1; sd.render_levels = 2
    return lisse(ob)
def profil_os(L, rb, rs, rh):
    """phalange/metacarpien : base large, diaphyse fine, tete arrondie"""
    return [(0.0, rb * 0.55), (0.003, rb * 0.95), (0.12 * L, rb), (0.3 * L, rs * 1.1), (0.55 * L, rs), (0.82 * L, rh * 0.95),
            (L - 0.004, rh), (L - 0.0015, rh * 0.8), (L, rh * 0.35)]
def profil_distale(L, rb):
    return [(0.0, rb * 0.55), (0.003, rb * 0.95), (0.25 * L, rb * 0.8), (0.6 * L, rb * 0.5), (0.85 * L, rb * 0.62), (L - 0.0015, rb * 0.55), (L, rb * 0.2)]
def profil_muscle(L, r):
    return [(0.0, r * 0.15), (0.08 * L, r * 0.45), (0.3 * L, r * 0.92), (0.5 * L, r), (0.72 * L, r * 0.82), (0.9 * L, r * 0.4), (L, r * 0.12)]
def tuyau(nom, pts, r, m, parent=None, ordre=3, res=12):
    cu = bpy.data.curves.new(nom, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.resolution_u = res; cu.use_fill_caps = True
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    sp.order_u = min(ordre, len(pts)); sp.use_endpoint_u = True
    return nouveau(nom, cu, m, parent)
def accrocher(courbe_ob, ancres):
    """chaque point de controle suit un objet (empty d'articulation). ancres = [objet par point]"""
    bpy.context.view_layer.update()
    for k, a in enumerate(ancres):
        if a is None:
            continue
        h = courbe_ob.modifiers.new(f"h{k}", "HOOK"); h.object = a
        h.vertex_indices_set([k])
        h.center = a.matrix_world.translation
        h.matrix_inverse = a.matrix_world.inverted() @ courbe_ob.matrix_world
    return courbe_ob
def bande(nom, r, larg, m, loc, parent, a0=R(200), a1=R(340)):
    """anneau partiel (poulie / ligament annulaire) autour de l'axe y"""
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); n = 16; rows = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        rows.append([bm.verts.new((rr * math.cos(a), yy, rr * math.sin(a))) for (rr, yy) in ((r, -larg / 2), (r + 0.0012, -larg / 2), (r + 0.0012, larg / 2), (r, larg / 2))])
    for k in range(n):
        for j in range(4):
            bm.faces.new([rows[k][j], rows[k + 1][j], rows[k + 1][(j + 1) % 4], rows[k][(j + 1) % 4]])
    bm.faces.new(rows[0]); bm.faces.new(list(reversed(rows[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent); ob.location = loc
    return lisse(ob)

# ------------------------------------------------------------------ squelette
# rayon: (nom, base metacarpien, tete metacarpien (MCP), longueurs phalanges, rayons, flexion de repos)
RAYONS = {
    "pouce":  dict(base=(-0.022, 0.028, -0.004), mcp=(-0.047, 0.064, -0.014), L=[0.032, 0.026], r=0.0074, ax=0.0),
    "index":  dict(base=(-0.015, 0.040, 0.0), mcp=(-0.022, 0.106, 0.002), L=[0.040, 0.024, 0.018], r=0.0068, ax=-0.0),
    "majeur": dict(base=(-0.003, 0.042, 0.0), mcp=(-0.003, 0.109, 0.003), L=[0.045, 0.028, 0.019], r=0.0072, ax=0.0),
    "annulaire": dict(base=(0.010, 0.040, 0.0), mcp=(0.015, 0.104, 0.002), L=[0.042, 0.027, 0.019], r=0.0066, ax=0.0),
    "auriculaire": dict(base=(0.021, 0.036, -0.001), mcp=(0.031, 0.093, 0.0), L=[0.033, 0.019, 0.017], r=0.0058, ax=0.0),
}
DOIGTS = ["pouce", "index", "majeur", "annulaire", "auriculaire"]

class Main:
    def __init__(self, nom, M, racine_loc=(0, 0, 0)):
        self.M = M
        self.root = vide(nom, racine_loc)
        self.art = {}          # (doigt, k) -> empty d'articulation (k=0 base metacarpien, 1 MCP, 2 PIP, 3 DIP, 4 bout)
        self.os = {}           # (doigt, k) -> objet os
        self.cart, self.lig, self.mus, self.tend, self.poul, self.art_s, self.nerfs, self.capteurs = [], [], [], [], [], [], [], []
        self.carpes, self.avantbras, self.coussinets, self.peau, self.ongles, self.capsules = [], [], [], [], [], []
        self.reposes = {}
        self._squelette()

    def _chaine(self, d):
        rd = RAYONS[d]; M = self.M
        base, mcp = Vector(rd["base"]), Vector(rd["mcp"])
        # empty base (CMC), oriente le long du metacarpien
        e0 = vide(f"{d}_CMC", base, self.root)
        dirv = (mcp - base).normalized()
        q = Vector((0, 1, 0)).rotation_difference(dirv)
        if d == "pouce":
            q = q @ Quaternion((0, 1, 0), R(-55))     # pouce tourne (pulpe vers les doigts)
        e0.rotation_mode = "QUATERNION"; e0.rotation_quaternion = q
        self.art[(d, 0)] = e0
        Lm = (mcp - base).length
        r = rd["r"]
        o = tourne(f"Metacarpien_{d}", profil_os(Lm, r * 1.15, r * 0.62, r * 1.05), M["os"], e0, ecrase=0.9)
        self.os[(d, 0)] = o
        prev = e0; y = Lm
        for k, L in enumerate(rd["L"]):
            e = vide(f"{d}_J{k + 1}", (0, y, 0), prev); e.rotation_mode = "XYZ"
            self.art[(d, k + 1)] = e
            rr = r * (0.95 - 0.12 * k)
            if k == len(rd["L"]) - 1:
                o = tourne(f"Phalange_{d}{k}", profil_distale(L, rr), M["os"], e, ecrase=0.8)
            else:
                o = tourne(f"Phalange_{d}{k}", profil_os(L, rr * 1.05, rr * 0.62, rr * 0.92), M["os"], e, ecrase=0.82)
            self.os[(d, k + 1)] = o
            # cartilage (calotte brillante) a la base de chaque phalange + tete
            c = sphere("Cartilage", (0, 0.0005, 0), rr * 0.93, M["cart"], 2, parent=e); c.scale = (1, 0.35, 0.85)
            self.cart.append(c)
            cap = sphere("Capsule", (0, 0, 0), rr * 1.35, M["synovie"], 2, parent=e); cap.scale = (1, 0.75, 1)
            self.capsules.append(cap)
            for sx in (-1, 1):
                lg = tuyau("Ligament", [(sx * rr * 1.0, -0.006, 0.0), (sx * rr * 1.12, 0.0, -0.001), (sx * rr * 1.0, 0.006, 0.0)], rr * 0.28, M["ligament"], parent=e)
                lg.scale = (1, 1, 1); self.lig.append(lg)
            prev = e; y = L
        bout = vide(f"{d}_Bout", (0, y, 0), prev); self.art[(d, len(rd["L"]) + 1)] = bout
        c = sphere("Cartilage", (0, Lm - 0.0005, 0), r * 0.95, M["cart"], 2, parent=e0); c.scale = (1, 0.35, 0.85); self.cart.append(c)

    def _squelette(self):
        M = self.M
        for d in DOIGTS:
            self._chaine(d)
        # carpes : 8 petits os en 2 rangees
        pos = [(-0.017, 0.008, -0.002, 0.0075), (-0.004, 0.006, 0.0, 0.0085), (0.009, 0.007, 0.0, 0.007), (0.019, 0.010, -0.004, 0.005),
               (-0.019, 0.025, -0.003, 0.0072), (-0.008, 0.026, 0.0, 0.0068), (0.003, 0.025, 0.0, 0.0085), (0.016, 0.024, 0.0, 0.0078)]
        random.seed(5)
        for (x, y, z, r) in pos:
            c = sphere("Carpe", (x, y, z), r, M["os"], 3, parent=self.root)
            c.scale = (random.uniform(0.85, 1.1), random.uniform(0.8, 1.0), random.uniform(0.7, 0.85)); self.carpes.append(c)
        # radius / cubitus (avant-bras)
        rad = tourne("Radius", [(-0.24, 0.007), (-0.2, 0.0085), (-0.12, 0.009), (-0.04, 0.012), (-0.012, 0.017), (-0.004, 0.018), (0.0, 0.012)], M["os"], self.root, ecrase=0.75)
        rad.location = (-0.012, 0, -0.001)
        uln = tourne("Cubitus", [(-0.24, 0.011), (-0.22, 0.012), (-0.12, 0.0085), (-0.03, 0.0075), (-0.01, 0.0085), (-0.002, 0.007), (0.0, 0.004)], M["os"], self.root, ecrase=0.85)
        uln.location = (0.016, -0.004, 0.0)
        self.avantbras = [rad, uln]

    # ------------------------------------------------------------------ poses
    def flexion(self, d, angles, fr, abd=None):
        """angles en degres pour J1..Jn (flexion vers la paume = rotation -x)."""
        for k, a in enumerate(angles):
            e = self.art.get((d, k + 1))
            if e is None:
                continue
            e.rotation_euler = (R(-a), 0, R(abd) if (abd is not None and k == 0) else 0)
            e.keyframe_insert("rotation_euler", frame=fr)
    def pose(self, p, fr):
        for d, v in p.items():
            if d == "pouce_cmc":
                e = self.art[("pouce", 0)]
                q0 = self.reposes.setdefault("pouce0", e.rotation_quaternion.copy())
                e.rotation_quaternion = q0 @ Quaternion((0, 0, 1), R(v[0])) @ Quaternion((1, 0, 0), R(-v[1]))
                e.keyframe_insert("rotation_quaternion", frame=fr)
            else:
                self.flexion(d, v[0], fr, v[1] if len(v) > 1 else None)

POSES = {
    "repos": {"pouce_cmc": (0, 0), "pouce": ([12, 10],), "index": ([12, 14, 8], -4), "majeur": ([14, 16, 8], 0), "annulaire": ([16, 18, 9], 4), "auriculaire": ([18, 20, 10], 8)},
    "plat": {"pouce_cmc": (0, 0), "pouce": ([4, 4],), "index": ([2, 3, 2], -6), "majeur": ([2, 3, 2], 0), "annulaire": ([2, 3, 2], 6), "auriculaire": ([2, 3, 2], 12)},
    "poing": {"pouce_cmc": (-35, 35), "pouce": ([35, 40],), "index": ([85, 95, 55], 0), "majeur": ([88, 98, 55], 0), "annulaire": ([90, 98, 55], 0), "auriculaire": ([90, 95, 50], 0)},
    "serre": {"pouce_cmc": (-30, 30), "pouce": ([25, 30],), "index": ([55, 60, 35], -2), "majeur": ([58, 62, 35], 0), "annulaire": ([60, 62, 35], 2), "auriculaire": ([62, 60, 32], 4)},
    "index_tire": {"pouce_cmc": (0, 0), "pouce": ([12, 10],), "index": ([60, 85, 50], -4), "majeur": ([14, 16, 8], 0), "annulaire": ([16, 18, 9], 4), "auriculaire": ([18, 20, 10], 8)},
}
def opposition(k):
    """pouce qui touche le doigt k (1 index .. 4 auriculaire)"""
    p = {d: v for d, v in POSES["repos"].items()}
    cible = DOIGTS[k]
    p["pouce_cmc"] = (-25 - 10 * k, 30 + 8 * k)
    p["pouce"] = ([20 + 5 * k, 25],)
    p[cible] = ([40 + 5 * k, 45, 20], 0)
    return p

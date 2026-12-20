"""Pose et marche pour les humains MakeHuman (rig 'default' de MPFB).
Directions donnees en (avant, gauche, haut) du personnage. Personnage au repos : regarde -Y, gauche = +X."""
import bpy, math
from mathutils import Vector, Matrix

def _vec(d, cote):
    f, g, h = d
    if cote == "R": g = -g
    v = Vector((g, -f, h))
    return v.normalized()

CHAINE = [("cuisse", ["upperleg01", "upperleg02"]), ("tibia", ["lowerleg01", "lowerleg02"]), ("pied", ["foot"]),
          ("bras", ["upperarm01", "upperarm02"]), ("avbras", ["lowerarm01", "lowerarm02"]), ("main", ["wrist"])]
DOIGTS = ["finger%d-%d" % (i, j) for i in range(2, 6) for j in (1, 2, 3)]

class Poseur:
    def __init__(self, rig):
        self.rig = rig
        self.P = rig.pose.bones
        for pb in self.P:
            pb.rotation_mode = "QUATERNION"

    def repos(self):
        for pb in self.P:
            pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)

    def viser(self, nom, v):
        bpy.context.view_layer.update()
        pb = self.P[nom]; cur = pb.matrix.copy()
        y = cur.to_3x3().col[1].normalized()
        q = y.rotation_difference(v)
        rot = q.to_matrix() @ cur.to_3x3().normalized()
        m = rot.to_4x4(); m.translation = cur.translation
        pb.matrix = m; pb.scale = (1, 1, 1)

    def tourner(self, nom, axe, angle):
        """rotation locale additionnelle (axe 'X','Y','Z' du bone)"""
        pb = self.P[nom]
        q = Matrix.Rotation(math.radians(angle), 4, axe).to_quaternion()
        pb.rotation_quaternion = pb.rotation_quaternion @ q

    def poser(self, pose, buste=(0.0, 0.0), tete=(0.0, 0.0), poing=0.0):
        """pose = {('cuisse','L'): (avant,gauche,haut), ...}; buste=(penche avant deg, torsion deg)"""
        self.repos()
        # buste : penche vers l'avant (rotation autour de +X = axe gauche) reparti sur spine
        for s in ("spine05", "spine04", "spine03", "spine02", "spine01"):
            if s in self.P and buste[0]:
                self.tourner(s, "X", buste[0] / 5.0)
        for cle, os_ in CHAINE:
            for cote in ("L", "R"):
                d = pose.get((cle, cote))
                if d is None: continue
                v = _vec(d, cote)
                for o in os_:
                    nom = "%s.%s" % (o, cote)
                    if nom in self.P: self.viser(nom, v)
        if tete[0] or tete[1]:
            for nom_, k_ in (("neck02", 0.4), ("head", 0.6)):
                if nom_ in self.P:
                    self.tourner(nom_, "Y", tete[0] * k_); self.tourner(nom_, "X", tete[1] * k_)
        if poing:
            for cote in ("L", "R"):
                for f in DOIGTS:
                    nom = "%s.%s" % (f, cote)
                    if nom in self.P: self.tourner(nom, "X", poing * (0.8 if f.endswith("-1") else 1.0))
        bpy.context.view_layer.update()

    def sol(self, z_sol=0.0, genoux=False):
        """descend/monte le squelette (bone root) pour que le pied (ou le genou) le plus bas touche z_sol"""
        bpy.context.view_layer.update()
        a = self.rig
        bas = min(min((a.matrix_world @ self.P["foot.%s" % c].tail).z, (a.matrix_world @ self.P["foot.%s" % c].head).z - 0.07) for c in "LR")
        if genoux:
            bas = min(bas, min((a.matrix_world @ self.P["lowerleg01.%s" % c].head).z - 0.06 for c in "LR"))
        dz = z_sol - bas
        pb = self.P["root"]; m = pb.matrix.copy()
        loc_local = a.matrix_world.inverted().to_3x3() @ Vector((0, 0, dz))
        m.translation = m.translation + loc_local; pb.matrix = m
        bpy.context.view_layer.update()

    def cle(self, fr):
        for pb in self.P:
            pb.keyframe_insert("rotation_quaternion", frame=fr)
        self.P["root"].keyframe_insert("location", frame=fr)

def _dir(angle_avant, lat=0.0):
    a = math.radians(angle_avant)
    return (math.sin(a), lat, -math.cos(a))

def jambes(p):
    """phase p (0..1) d'un cycle de marche -> pose des jambes. p=0 : talon gauche pose devant."""
    out = {}
    for cote, ph in (("L", p), ("R", (p + 0.5) % 1.0)):
        th = 21 * math.cos(2 * math.pi * ph)
        k = 6 + 55 * math.exp(-((ph - 0.7) / 0.13) ** 2) + 12 * math.exp(-((ph - 0.12) / 0.07) ** 2)
        out[("cuisse", cote)] = _dir(th, 0.05)
        out[("tibia", cote)] = _dir(th - k, 0.03)
        pied = -25 + 30 * math.exp(-((ph - 0.6) / 0.08) ** 2) - 10 * math.exp(-((ph - 0.02) / 0.06) ** 2)
        a = math.radians(pied)
        out[("pied", cote)] = (math.cos(a), 0.0, -0.5 + math.sin(a) * 1.2)
    return out

# porte le fusil en travers (position "patrouille") : main droite a la poignee, main gauche sous le garde-main
FUSIL_BRAS = {("bras", "R"): (0.0, -0.12, -1.0), ("avbras", "R"): (1.0, 0.3, 0.05), ("main", "R"): (1.0, 0.25, -0.1),
              ("bras", "L"): (0.75, 0.0, -0.7), ("avbras", "L"): (1.0, -0.3, 0.05), ("main", "L"): (1.0, -0.2, 0.0)}
BRAS_BAS = {("bras", "L"): (0.03, 0.15, -1), ("bras", "R"): (0.03, 0.15, -1), ("avbras", "L"): (0.2, 0.05, -1),
            ("avbras", "R"): (0.2, 0.05, -1), ("main", "L"): (0.15, 0.0, -1), ("main", "R"): (0.15, 0.0, -1)}

def bras_balance(p, amp=14):
    out = {}
    for cote, ph in (("L", (p + 0.5) % 1.0), ("R", p)):
        a = amp * math.cos(2 * math.pi * ph)
        out[("bras", cote)] = (math.sin(math.radians(a)), 0.12, -math.cos(math.radians(a)))
        out[("avbras", cote)] = (math.sin(math.radians(a + 18)), 0.05, -math.cos(math.radians(a + 18)))
        out[("main", cote)] = (math.sin(math.radians(a + 15)), 0.0, -math.cos(math.radians(a + 15)))
    return out

# ------------------------------------------------------------------ poses statiques (avant, gauche, haut)
def _d(*v): return v
DEBOUT = {("cuisse", c): (0.0, 0.05, -1) for c in "LR"}
DEBOUT.update({("tibia", c): (0.0, 0.03, -1) for c in "LR"}); DEBOUT.update({("pied", c): (1.0, 0.0, -0.5) for c in "LR"})
GENOU = {("cuisse", "R"): (0.05, 0.05, -1), ("tibia", "R"): (-1, 0.0, -0.12), ("pied", "R"): (-1, 0, -0.4),
         ("cuisse", "L"): (1, 0.12, -0.12), ("tibia", "L"): (0.0, 0.03, -1), ("pied", "L"): (1, 0, -0.5)}
ACCROUPI = {("cuisse", c): (1, 0.25, 0.25) for c in "LR"}
ACCROUPI.update({("tibia", c): (-0.3, 0.05, -1) for c in "LR"}); ACCROUPI.update({("pied", c): (1, 0.1, -0.35) for c in "LR"})
TOMBE = {("cuisse", "R"): (0.25, 0.0, -1), ("tibia", "R"): (0.1, 0.0, -1), ("pied", "R"): (1, 0, -0.6),
         ("cuisse", "L"): (0.55, 0.15, -1), ("tibia", "L"): (-1, 0.05, -0.05), ("pied", "L"): (-1, 0, -0.3)}
RAMPE = {("cuisse", c): (0.08, 0.1, -1) for c in "LR"}
RAMPE.update({("tibia", c): (0.0, 0.08, -1) for c in "LR"}); RAMPE.update({("pied", c): (-1, 0, -0.35) for c in "LR"})

def melange(a, b, u):
    """interpole deux poses (dicts de directions)"""
    out = dict(a)
    for k, vb in b.items():
        va = a.get(k, vb)
        out[k] = tuple(x * (1 - u) + y * u for x, y in zip(va, vb))
    return out

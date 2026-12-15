"""Vrai personnage 3D (modele glTF rigge, homme en costume et chapeau) pose par directions d'os.
H = charger("Inventeur") ; H.racine = objet vide a placer (au sol, regarde +X).
H.poser(dict) : pour chaque os, direction voulue dans le repere du personnage (avant, gauche, haut).
H.cle(fr) : enregistre la pose courante a l'image fr."""
import bpy, math
from mathutils import Vector, Matrix
from commun import col

GLB = "/home/user/assets/humains/readyplayer.me.glb"
OS_POSES = ["Spine", "Spine1", "Spine2", "Neck", "Head",
            "LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand",
            "LeftUpLeg", "LeftLeg", "LeftFoot", "RightUpLeg", "RightLeg", "RightFoot"]

def _n(v):
    v = Vector(v); return v.normalized() if v.length > 1e-6 else Vector((0, 0, 1))

class Humain:
    def __init__(self, nom):
        avant = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=GLB)
        nv = [o for o in bpy.data.objects if o not in avant]
        for o in nv:
            if o.name.startswith("Icosphere"):
                bpy.data.objects.remove(o, do_unlink=True)
        nv = [o for o in bpy.data.objects if o not in avant]
        for o in nv:   # l'import lie au contexte courant : rien a faire de plus
            o.name = nom + "_" + o.name
        self.arm = [o for o in nv if o.type == "ARMATURE"][0]
        self.meshes = [o for o in nv if o.type == "MESH"]
        for o in self.meshes:
            o.data.materials and None
        self.racine = bpy.data.objects.new(nom, None); col().objects.link(self.racine)
        bpy.context.view_layer.update()
        a = self.arm
        # repere du personnage (espace armature) mesure au repos
        P = {b.name: b for b in a.pose.bones}
        self.P = P
        pied = (P["LeftToeBase"].head + P["RightToeBase"].head) / 2 - (P["LeftFoot"].head + P["RightFoot"].head) / 2
        self.haut = _n(P["Head"].head - P["Hips"].head)
        self.avant = _n(pied - pied.dot(self.haut) * self.haut)
        self.gauche = _n(self.haut.cross(self.avant))
        if (P["LeftUpLeg"].head - P["Hips"].head).dot(self.gauche) < 0:
            self.gauche = -self.gauche
        self.h_pied = min(P["LeftFoot"].head.dot(self.haut), P["RightFoot"].head.dot(self.haut))
        self.h_orteil = min(P["LeftToe_End"].head.dot(self.haut), P["RightToe_End"].head.dot(self.haut))
        self.hanche0 = P["Hips"].location.copy()
        # orientation : le personnage regarde +X, la racine est au sol
        M = Matrix((self.avant, self.gauche, self.haut)).transposed()   # colonnes = axes perso dans l'espace armature
        a.parent = self.racine
        a.matrix_parent_inverse = Matrix.Identity(4)
        a.location = (0, 0, 0); a.rotation_mode = "QUATERNION"
        a.rotation_quaternion = M.inverted().to_quaternion()
        a.scale = (1, 1, 1)
        bpy.context.view_layer.update()
        a.location = (0, 0, -min((a.matrix_world @ P[n].head).z for n in ("LeftFoot", "RightFoot")) + 0.085)
        for pb in a.pose.bones:
            pb.rotation_mode = "QUATERNION"
        self.repos = {n: P[n].matrix.copy() for n in P}

    def vec(self, v):
        """Direction (avant, gauche, haut) du personnage -> espace armature."""
        f, g, h = v
        return _n(self.avant * f + self.gauche * g + self.haut * h)

    def repos_os(self):
        for pb in self.arm.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)

    def viser(self, nom, d):
        bpy.context.view_layer.update()
        pb = self.P[nom]; cur = pb.matrix.copy()
        y = cur.to_3x3().col[1].normalized()
        q = y.rotation_difference(self.vec(d))
        rot = q.to_matrix() @ cur.to_3x3().normalized()
        m = rot.to_4x4(); m.translation = cur.translation
        pb.matrix = m
        pb.scale = (1, 1, 1)   # pas de derive d'echelle (sinon les mains explosent)

    def poser(self, pose, abaisse=0.0):
        """pose = {os: (avant, gauche, haut)} ; les os absents restent au repos (bras le long du corps par defaut)."""
        self.repos_os()
        base = dict(POSE_BASE); base.update(pose)
        for nom in OS_POSES:
            if nom in base:
                self.viser(nom, base[nom])
        # descendre le bassin (accroupi, assis) : le long de l'axe haut
        if abaisse:
            pb = self.P["Hips"]
            m = pb.matrix.copy(); m.translation = m.translation - self.haut * abaisse; pb.matrix = m
        bpy.context.view_layer.update()

    def au_sol(self):
        """Hauteur (repere monde) a retrancher pour que le pied le plus bas touche le sol."""
        bpy.context.view_layer.update()
        a = self.arm
        z = min(min((a.matrix_world @ self.P[n].head).z for n in ("LeftFoot", "RightFoot")) - 0.085,
                min((a.matrix_world @ self.P[n].head).z for n in ("LeftToe_End", "RightToe_End")) - 0.01)
        return z - self.racine.matrix_world.translation.z

    def cle(self, fr):
        for nom in OS_POSES + ["Hips"]:
            pb = self.P[nom]
            pb.keyframe_insert("rotation_quaternion", frame=fr)
            if nom == "Hips":
                pb.keyframe_insert("location", frame=fr)

# directions (avant, gauche, haut). Gauche du personnage = +gauche.
BAS = (0, 0, -1)
POSE_BASE = {"LeftArm": (0.05, 0.16, -1), "RightArm": (0.05, -0.16, -1), "LeftForeArm": (0.25, 0.05, -1), "RightForeArm": (0.25, -0.05, -1),
             "LeftHand": (0.2, 0.02, -1), "RightHand": (0.2, -0.02, -1),
             "LeftUpLeg": (0.0, 0.02, -1), "RightUpLeg": (0.0, -0.02, -1), "LeftLeg": (-0.02, 0.0, -1), "RightLeg": (-0.02, 0.0, -1)}

def penche(a):
    """Colonne penchee vers l'avant de a degres."""
    r = math.radians(a); d = (math.sin(r), 0, math.cos(r))
    return {"Spine": d, "Spine1": d, "Spine2": d, "Neck": (math.sin(r * 0.4), 0, math.cos(r * 0.4)), "Head": (0.05, 0, 1)}

def jambe(cote, cuisse, tibia):
    s = "Left" if cote == "G" else "Right"
    return {s + "UpLeg": cuisse, s + "Leg": tibia}

def marche(phase, ampl=1.0, base=None):
    s = math.sin(phase); c = math.cos(phase)
    p = dict(base or {})
    def jb(sg):   # sg = +1 jambe en avant
        a = math.radians(26) * sg * ampl
        cuisse = (math.sin(a), 0, -math.cos(a))
        flex = math.radians(max(0.0, 40 * math.sin(phase * (1 if sg >= 0 else 1) - 1.2)) * ampl)
        return cuisse
    aG = math.radians(26 * s * ampl); aD = -aG
    kG = math.radians(38 * max(0.0, -c) * ampl + 6); kD = math.radians(38 * max(0.0, c) * ampl + 6)
    p.update(jambe("G", (math.sin(aG), 0.02, -math.cos(aG)), (math.sin(aG - kG), 0.0, -math.cos(aG - kG))))
    p.update(jambe("D", (math.sin(aD), -0.02, -math.cos(aD)), (math.sin(aD - kD), 0.0, -math.cos(aD - kD))))
    bG = math.radians(-20 * s * ampl)
    p.setdefault("LeftArm", (math.sin(bG), 0.16, -math.cos(bG))); p.setdefault("RightArm", (math.sin(-bG), -0.16, -math.cos(-bG)))
    p.setdefault("LeftForeArm", (math.sin(bG) + 0.35, 0.05, -1)); p.setdefault("RightForeArm", (math.sin(-bG) + 0.35, -0.05, -1))
    return p

POSES = {
    "debout": {},
    "tire": {**penche(22), "LeftArm": (0.55, 0.12, -0.8), "RightArm": (0.55, -0.12, -0.8),
             "LeftForeArm": (0.35, -0.1, 0.9), "RightForeArm": (0.35, 0.1, 0.9),
             **jambe("G", (0.45, 0.02, -1), (0.05, 0, -1)), **jambe("D", (-0.35, -0.02, -1), (-0.6, 0, -1))},
    "pousse": {**penche(32), "LeftArm": (0.9, 0.12, -0.35), "RightArm": (0.9, -0.12, -0.35),
               "LeftForeArm": (1, 0.0, -0.25), "RightForeArm": (1, 0.0, -0.25), "LeftHand": (1, 0, -0.1), "RightHand": (1, 0, -0.1),
               **jambe("G", (0.5, 0.02, -1), (0.0, 0, -1)), **jambe("D", (-0.4, -0.02, -1), (-0.75, 0, -1))},
    "assis": {"LeftArm": (0.55, 0.08, -0.85), "RightArm": (0.55, -0.08, -0.85),
              "LeftForeArm": (1, -0.1, 0.25), "RightForeArm": (1, 0.1, 0.25), "LeftHand": (1, 0, 0.2), "RightHand": (1, 0, 0.2),
              **jambe("G", (1, 0.06, -0.08), (0.15, 0, -1)), **jambe("D", (1, -0.06, -0.08), (0.15, 0, -1))},
    "admire": {"LeftArm": (0.1, 0.3, -1), "RightArm": (0.5, -0.1, -0.7), "RightForeArm": (0.2, 0.2, 1), "Head": (0.15, 0, 1)},
}

def charger(nom):
    return Humain(nom)

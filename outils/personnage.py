"""Personnage articule (ouvrier casque) pour les videos Blender.
Squelette d'objets vides : racine (au sol) > bassin > torse > cou > tete ; epaules > bras > avant-bras > main ;
hanches > cuisse > tibia > pied. Les membres pendent selon -Z ; l'avant du personnage est +X.
Rotation Y negative d'une cuisse ou d'un bras = vers l'avant."""
import bpy, bmesh, math
from mathutils import Vector
from commun import col, mat, lisse, cle, f, _fcurves
R = math.radians

_M = {}
def _mats():
    if not _M:
        _M.update(peau=mat("PeauPerso", (0.80, 0.52, 0.38), 0.5), veste=mat("VesteTravail", (0.08, 0.22, 0.55), 0.75),
                  gilet=mat("GiletOrange", (1.0, 0.35, 0.02), 0.6), bande=mat("BandeReflet", (0.9, 0.9, 0.85), 0.3, metal=0.3),
                  pantalon=mat("PantalonTravail", (0.16, 0.17, 0.2), 0.85), botte=mat("Botte", (0.22, 0.12, 0.05), 0.5),
                  casque=mat("Casque", (1.0, 0.75, 0.0), 0.25), ceinture=mat("CeinturePerso", (0.05, 0.04, 0.03), 0.5),
                  cheveux=mat("Cheveux", (0.12, 0.07, 0.04), 0.7), yeux=mat("Yeux", (0.02, 0.02, 0.02), 0.2))
    return _M

def _obj(nom, me, m, parent):
    o = bpy.data.objects.new(nom, me); col().objects.link(o)
    o.data.materials.append(m); o.parent = parent
    return lisse(o)

def loft(nom, profil, m, parent, n=20, z0=0.0, sens=-1, ex=1.0):
    """Volume de revolution (section elliptique ex:1) le long de Z. profil = [(t, rayon)], t en metres depuis l'articulation."""
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); anneaux = []
    for t, r in profil:
        anneaux.append([bm.verts.new((r * ex * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z0 + sens * t))
                        for i in range(n)])
    for a, b in zip(anneaux, anneaux[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    for an, t in ((anneaux[0], 0), (anneaux[-1], 1)):
        c = bm.verts.new(sum((v.co for v in an), Vector()) / n)
        for i in range(n):
            bm.faces.new([an[i], an[(i + 1) % n], c])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return _obj(nom, me, m, parent)

def capsule(L, r0, r1, k=5):
    """Profil arrondi aux deux bouts."""
    p = []
    for i in range(k + 1):
        a = R(90) * (1 - i / k); p.append((r0 * (1 - math.cos(a)) * 0.9, max(0.004, r0 * math.sin(R(90) - a + 1e-3))))
    for i in range(1, 6):
        u = i / 6; p.append((r0 + (L - r0 - r1) * u, r0 + (r1 - r0) * u))
    for i in range(k + 1):
        a = R(90) * i / k; p.append((L - r1 + r1 * math.sin(a) * 0.9, max(0.004, r1 * math.cos(a))))
    return p

def ellipsoide(nom, c, rx, ry, rz, m, parent, n=24):
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=n // 2, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * rx + c[0], v.co.y * ry + c[1], v.co.z * rz + c[2]))
    bm.to_mesh(me); bm.free()
    return _obj(nom, me, m, parent)

def vide(nom, loc, parent):
    o = bpy.data.objects.new(nom, None); col().objects.link(o); o.location = loc; o.parent = parent
    return o

def personnage(nom, gilet=True):
    M = _mats(); J = {}
    racine = vide(nom, (0, 0, 0), None); J["racine"] = racine
    bassin = vide(nom + "Bassin", (0, 0, 0.96), racine); J["bassin"] = bassin
    # torse (section elliptique : profondeur X plus faible que largeur Y)
    torse = vide(nom + "Torse", (0, 0, 0.0), bassin); J["torse"] = torse
    prof = [(0.0, 0.0), (0.0, 0.15), (0.06, 0.165), (0.18, 0.15), (0.32, 0.165), (0.44, 0.185), (0.52, 0.17), (0.57, 0.12), (0.59, 0.0)]
    loft(nom + "Buste", prof, M["veste"], torse, sens=1, ex=0.62)
    if gilet:
        g = loft(nom + "Gilet", [(0.10, 0.0), (0.10, 0.158), (0.20, 0.158), (0.32, 0.172), (0.44, 0.192), (0.50, 0.18), (0.50, 0.0)],
                 M["gilet"], torse, sens=1, ex=0.66)
        for z in (0.24, 0.34):
            loft(nom + "Bande", [(z, 0.0), (z, 0.175 + (z - 0.24) * 0.14), (z + 0.025, 0.176 + (z - 0.24) * 0.14), (z + 0.025, 0.0)],
                 M["bande"], torse, sens=1, ex=0.67)
    ellipsoide(nom + "Hanches", (0.0, 0, -0.03), 0.115, 0.175, 0.1, M["pantalon"], torse)
    loft(nom + "Ceint", [(0.0, 0.0), (0.0, 0.155), (0.05, 0.157), (0.05, 0.0)], M["ceinture"], torse, sens=1, ex=0.64)
    # cou + tete (la tete regarde +X)
    cou = vide(nom + "Cou", (0, 0, 0.57), torse); J["cou"] = cou
    loft(nom + "CouM", [(0, 0.0), (0, 0.062), (0.08, 0.058), (0.08, 0.0)], M["peau"], cou, sens=1)
    tete = vide(nom + "Tete", (0.0, 0, 0.06), cou); J["tete"] = tete
    ellipsoide(nom + "Crane", (0.0, 0, 0.12), 0.112, 0.1, 0.13, M["peau"], tete)
    ellipsoide(nom + "Machoire", (0.03, 0, 0.06), 0.085, 0.08, 0.07, M["peau"], tete)
    ellipsoide(nom + "Nez", (0.105, 0, 0.11), 0.018, 0.014, 0.025, M["peau"], tete, 12)
    for y in (-0.035, 0.035):
        ellipsoide(nom + "Oeil", (0.093, y, 0.14), 0.008, 0.012, 0.012, M["yeux"], tete, 10)
        ellipsoide(nom + "Oreille", (0.0, y * 2.75, 0.12), 0.02, 0.012, 0.03, M["peau"], tete, 10)
    ellipsoide(nom + "Cheveux", (-0.02, 0, 0.14), 0.1, 0.098, 0.11, M["cheveux"], tete)
    ellipsoide(nom + "Casque", (0.0, 0, 0.18), 0.118, 0.108, 0.1, M["casque"], tete)
    loft(nom + "Visiere", [(0, 0.0), (0, 0.135), (0.012, 0.135), (0.012, 0.0)], M["casque"], tete, sens=1, z0=0.165, ex=1.12)
    # bras
    for c, y in (("G", 0.205), ("D", -0.205)):
        ep = vide(nom + "Epaule" + c, (0, y, 0.49), torse); J["epaule" + c] = ep
        ellipsoide(nom + "Deltoide", (0, 0, -0.01), 0.06, 0.06, 0.06, M["veste"], ep)
        loft(nom + "Bras", capsule(0.30, 0.058, 0.046), M["veste"], ep)
        co = vide(nom + "Coude" + c, (0, 0, -0.285), ep); J["coude" + c] = co
        loft(nom + "AvBras", capsule(0.26, 0.046, 0.036), M["veste"], co)
        po = vide(nom + "Poignet" + c, (0, 0, -0.255), co); J["poignet" + c] = po
        ellipsoide(nom + "Main", (0.0, 0, -0.065), 0.028, 0.042, 0.065, M["peau"], po)
        ellipsoide(nom + "Pouce", (0.03, 0.0, -0.03), 0.014, 0.014, 0.03, M["peau"], po, 10)
    # jambes
    for c, y in (("G", 0.095), ("D", -0.095)):
        ha = vide(nom + "Hanche" + c, (0, y, 0.0), bassin); J["hanche" + c] = ha
        loft(nom + "Cuisse", capsule(0.47, 0.088, 0.062), M["pantalon"], ha)
        ge = vide(nom + "Genou" + c, (0, 0, -0.45), ha); J["genou" + c] = ge
        loft(nom + "Tibia", capsule(0.44, 0.062, 0.048), M["pantalon"], ge)
        ch = vide(nom + "Cheville" + c, (0, 0, -0.43), ge); J["cheville" + c] = ch
        ellipsoide(nom + "Chaussure", (0.06, 0, -0.04), 0.135, 0.055, 0.05, M["botte"], ch)
        ellipsoide(nom + "Tige", (0.0, 0, 0.0), 0.06, 0.058, 0.07, M["botte"], ch, 16)
    for o in J.values():
        o.rotation_mode = "XYZ"
    return J

# ------------------------------------------------------------------ poses
# angle (degres) par articulation : (rx, ry, rz). Valeurs absentes = 0.
POSES = {
    "debout": {"epauleG": (-6, 0, 0), "epauleD": (6, 0, 0), "coudeG": (0, -10, 0), "coudeD": (0, -10, 0)},
    "tire": {"torse": (0, 22, 0), "tete": (0, -14, 0), "epauleG": (-10, -30, 0), "epauleD": (10, -30, 0),
             "coudeG": (0, -105, 0), "coudeD": (0, -105, 0), "hancheG": (0, -38, 0), "genouG": (0, 30, 0),
             "hancheD": (0, 20, 0), "genouD": (0, 8, 0), "chevilleG": (0, 5, 0), "chevilleD": (0, -18, 0)},
    "pousse": {"torse": (0, 30, 0), "tete": (0, -22, 0), "epauleG": (-6, -75, 0), "epauleD": (6, -75, 0),
               "coudeG": (0, -15, 0), "coudeD": (0, -15, 0), "hancheG": (0, -45, 0), "genouG": (0, 40, 0),
               "hancheD": (0, 25, 0), "genouD": (0, 10, 0), "chevilleD": (0, -25, 0)},
    "assis": {"hancheG": (0, -90, 0), "hancheD": (0, -90, 0), "genouG": (0, 85, 0), "genouD": (0, 85, 0),
              "chevilleG": (0, -5, 0), "chevilleD": (0, -5, 0),
              "epauleG": (-4, -45, 0), "epauleD": (4, -45, 0), "coudeG": (0, -35, 0), "coudeD": (0, -35, 0)},
    "bras_haut": {"epauleG": (-20, -160, 0), "epauleD": (20, -160, 0), "coudeG": (0, -10, 0), "coudeD": (0, -10, 0)},
}
ARTICULATIONS = ["torse", "cou", "tete", "epauleG", "epauleD", "coudeG", "coudeD", "poignetG", "poignetD",
                 "hancheG", "hancheD", "genouG", "genouD", "chevilleG", "chevilleD"]

def marche(phase, ampl=1.0, base=None):
    """Pose de marche a la phase donnee (radians), ajoutee a une pose de base."""
    p = {k: list(v) for k, v in (base or POSES["debout"]).items()}
    def add(j, ry):
        v = p.setdefault(j, [0, 0, 0]); v[1] += ry
    s = math.sin(phase)
    add("hancheG", -28 * s * ampl); add("hancheD", 28 * s * ampl)
    add("genouG", 35 * max(0.0, math.sin(phase - 1.2)) * ampl + 5); add("genouD", 35 * max(0.0, math.sin(phase + math.pi - 1.2)) * ampl + 5)
    add("chevilleG", -8 * s * ampl); add("chevilleD", 8 * s * ampl)
    add("epauleG", 22 * s * ampl); add("epauleD", -22 * s * ampl)
    add("coudeG", -12 * ampl); add("coudeD", -12 * ampl)
    return {k: tuple(v) for k, v in p.items()}

def poser(J, pose, fr=None, bassin_z=None):
    """Applique une pose (nom ou dict) ; si fr est donne, pose une cle a cette image."""
    if isinstance(pose, str):
        pose = POSES[pose]
    for j in ARTICULATIONS:
        rx, ry, rz = pose.get(j, (0, 0, 0))
        J[j].rotation_euler = (R(rx), R(ry), R(rz))
        if fr is not None:
            J[j].keyframe_insert("rotation_euler", frame=fr)
    if bassin_z is not None:
        J["bassin"].location.z = bassin_z
        if fr is not None:
            J["bassin"].keyframe_insert("location", frame=fr)

def au_sol(J, sol=0.0, fr=None):
    """Descend/monte le bassin pour que la chaussure la plus basse touche le sol."""
    bpy.context.view_layer.update()
    zmin = 1e9
    for o in J["racine"].children_recursive:
        if "Chaussure" in o.name:
            for c in o.bound_box:
                zmin = min(zmin, (o.matrix_world @ Vector(c)).z)
    J["bassin"].location.z -= (zmin - sol)
    if fr is not None:
        J["bassin"].keyframe_insert("location", frame=fr)

def melange(a, b, u):
    a = POSES[a] if isinstance(a, str) else a; b = POSES[b] if isinstance(b, str) else b
    out = {}
    for j in ARTICULATIONS:
        va, vb = a.get(j, (0, 0, 0)), b.get(j, (0, 0, 0))
        out[j] = tuple(x + (y - x) * u for x, y in zip(va, vb))
    return out

def cacher(J, t_on, t_off=None):
    from commun import visible
    visible(J["racine"], t_on, t_off)

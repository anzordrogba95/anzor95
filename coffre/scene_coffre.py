"""Video 'Le coffre-fort' : un probleme, une amelioration, jusqu'a la porte de 20 tonnes.
python scene_coffre.py --test 1,5,9 [--out DIR]   |   --range a:b"""
import sys, math, random, os
sys.path.insert(0, "/home/user/outils")
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
from commun import *
from commun import _fcurves
from temps import W, Wc, DUREE
R = math.radians
TAU = 2 * math.pi
REAL = os.environ.get("REALISTE") == "1"
if REAL:
    import realiste
    realiste.HDRI = "studio_small_09"

s = init(DUREE, graine=11)
random.seed(11)
P = lambda k: W("problem", k)          # debut du k-ieme "Problem:"
SO = lambda k: Wc("So", k)

# ------------------------------------------------------------------ materiaux
def pbr(nom, tex, taille, rgb=(0.3, 0.3, 0.3), relief=0.4, clair=1.0, teinte=None, ft=0.0, metal=0.0, rough_add=0.0):
    m = mat(nom, rgb, 0.6, metal=metal)
    if REAL:
        realiste._pbr(m, tex, taille, teinte=teinte, force_teinte=ft, relief=relief, clair=clair, rough_add=rough_add)
        b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Metallic"].default_value = metal
    return m

def xray(m):
    """le materiau peut devenir transparent (vue 'rayons X') : alpha anime"""
    b = m.node_tree.nodes["Principled BSDF"]
    try: m.blend_method = "BLEND"
    except Exception: pass
    return b

M = dict(
    plancher=pbr("Plancher", "brown_planks_05", 1.6, (0.35, 0.22, 0.12), 0.5),
    brique=pbr("Brique", "red_brick_03", 1.4, (0.5, 0.22, 0.15), 0.6, clair=0.85),
    caisse=pbr("Caisse", "brown_planks_08", 0.5, (0.45, 0.3, 0.16), 0.5),
    fer=pbr("Fer", "rusty_metal_02", 0.7, (0.25, 0.24, 0.23), 0.35, clair=0.55, teinte=(0.35, 0.36, 0.4), ft=0.6, metal=0.6),
    porte=pbr("AcierPorte", "metal_plate", 0.6, (0.3, 0.32, 0.35), 0.25, clair=0.7, teinte=(0.42, 0.45, 0.5), ft=0.4, metal=0.85),
    trempe=mat("AcierTrempe", (0.08, 0.1, 0.16), 0.25, metal=1.0),
    cuivre=mat("Cuivre", (0.95, 0.45, 0.25), 0.25, metal=1.0),
    laiton=mat("Laiton", (0.85, 0.62, 0.25), 0.3, metal=1.0),
    acier=mat("AcierPoli", (0.75, 0.76, 0.78), 0.2, metal=1.0),
    noir=mat("NoirMat", (0.02, 0.02, 0.02), 0.7),
    manche=pbr("Manche", "bark_brown_02", 0.1, (0.4, 0.25, 0.12), 0.2, clair=1.2),
    billet=mat("Billet", (0.35, 0.5, 0.3), 0.8, bruit=0.4, echelle=40),
    bande=mat("BandeBillet", (0.85, 0.8, 0.6), 0.7),
    rouge=mat("PeintureRouge", (0.6, 0.04, 0.03), 0.4),
    jaune=mat("PeintureJaune", (0.9, 0.6, 0.05), 0.45),
    cadran=mat("Cadran", (0.92, 0.9, 0.84), 0.4),
    beton=pbr("BetonCF", "concrete_wall_008", 1.5, (0.5, 0.5, 0.5), 0.4),
    sol_b=pbr("SolBanque", "concrete_floor_painted", 2.0, (0.4, 0.4, 0.42), 0.3),
    fer_beton=pbr("Armature", "rusty_metal_02", 0.3, (0.3, 0.15, 0.08), 0.3, metal=0.5),
    flamme=mat_emission("Flamme", (0.35, 0.6, 1.0), 25.0),
    chaud=mat_emission("ChaudOrange", (1.0, 0.35, 0.05), 0.0),
    etinc=mat_emission("Etincelle", (1.0, 0.65, 0.2), 40.0),
    led_v=mat_emission("LedVerte", (0.1, 1.0, 0.25), 0.0),
    led_r=mat_emission("LedRouge", (1.0, 0.04, 0.02), 0.0),
    onde=mat_emission("Onde", (1.0, 0.15, 0.1), 0.0),
)
XR = [xray(M["porte"]), xray(M["fer"])]
XB = xray(M["beton"])

def biseau(ob, w=0.006, segs=2):
    md = ob.modifiers.new("Biseau", "BEVEL"); md.width = w; md.segments = segs; md.limit_method = "ANGLE"
    return ob

def cle_entree(m, entree, t, v, noeud="Principled BSDF"):
    sock = m.node_tree.nodes[noeud].inputs[entree]
    sock.default_value = v; sock.keyframe_insert("default_value", frame=f(t))

def cle_emission(m, t, v):
    n = next(n for n in m.node_tree.nodes if n.type == "EMISSION")
    n.inputs[1].default_value = v; n.inputs[1].keyframe_insert("default_value", frame=f(t))

def alpha(b, t, v):
    b.inputs["Alpha"].default_value = v; b.inputs["Alpha"].keyframe_insert("default_value", frame=f(t))

def rayons_x(bs, t0, t1, bas=0.33, d=0.4):
    """fenetre de transparence [t0, t1]"""
    for b in bs:
        alpha(b, t0 - 0.01, 1.0); alpha(b, t0 + d, bas)
        if t1 is not None:
            alpha(b, t1 - d, bas); alpha(b, t1, 1.0)

for b in XR + [XB]:
    alpha(b, 0, 1.0)

# ------------------------------------------------------------------ salle A : cave d'une vieille banque
boite("PlancherA", -4, 4, -4, 2.2, -0.05, 0, M["plancher"])
boite("MurFond", -4, 4, 2.2, 2.5, 0, 3.2, M["brique"])
boite("MurGauche", -4.3, -4, -4, 2.5, 0, 3.2, M["brique"])
boite("MurDroit", 4, 4.3, -4, 2.5, 0, 3.2, M["brique"])
boite("Plafond", -4.3, 4.3, -4, 2.5, 3.2, 3.4, M["plancher"])
for i, x in enumerate((-2.6, -0.9, 0.9, 2.6)):
    boite(f"Poutre{i}", x - 0.1, x + 0.1, -4, 2.2, 2.95, 3.2, M["manche"])
if REAL:
    realiste.instance("Barrel_01", (-2.6, 1.5, 0), rot_z=0.4, hauteur=0.9)
    realiste.instance("Barrel_01", (-3.3, 1.1, 0), rot_z=1.4, hauteur=0.9)
    realiste.instance("steel_frame_shelves_01", (2.7, 1.75, 0), rot_z=0, hauteur=1.9)
    realiste.instance("Lantern_01", (1.6, 1.9, 1.35), hauteur=0.35)
boite("Etagere", 1.2, 2.0, 1.75, 2.2, 1.25, 1.33, M["manche"])

# ------------------------------------------------------------------ eclairage
def lumiere(nom, typ, loc, energie, rgb=(1, 1, 1), taille=1.0, rot=None):
    ld = bpy.data.lights.new(nom, typ); ld.energy = energie; ld.color = rgb
    if typ == "AREA": ld.size = taille
    elif typ in ("POINT", "SPOT"): ld.shadow_soft_size = taille
    o = bpy.data.objects.new(nom, ld); col().objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    return o
LA = [lumiere("LampeCave", "POINT", (1.6, 1.8, 1.75), 120, (1.0, 0.72, 0.42), 0.15),
      lumiere("CleCave", "AREA", (1.5, -2.5, 2.9), 260, (1.0, 0.86, 0.7), 2.0, (R(35), 0, R(25))),
      lumiere("Remplissage", "AREA", (-2.5, -2.0, 2.4), 90, (0.75, 0.85, 1.0), 2.5, (R(40), 0, R(-50)))]

# ------------------------------------------------------------------ argent
def liasse(nom, loc, parent=None, rz=0.0):
    e = vide(nom, loc, parent); e.rotation_euler = (0, 0, rz)
    biseau(boite(nom + "B", -0.078, 0.078, -0.035, 0.035, 0, 0.05, M["billet"], parent=e), 0.003)
    boite(nom + "Bd", -0.012, 0.012, -0.036, 0.036, -0.001, 0.051, M["bande"], parent=e)
    return e

# ------------------------------------------------------------------ 1. caisse en bois + cadenas
t1 = W("wooden"); tp1 = P(1); tvole = W("walks")
caisse = vide("Caisse", (0, 0, 0))
for nom, a in (("CF", (-0.3, 0.3, -0.2, -0.17, 0, 0.32)), ("CA", (-0.3, 0.3, 0.17, 0.2, 0, 0.32)),
               ("CG", (-0.3, -0.27, -0.17, 0.17, 0, 0.32)), ("CD", (0.27, 0.3, -0.17, 0.17, 0, 0.32)),
               ("CB", (-0.27, 0.27, -0.17, 0.17, 0, 0.03))):
    biseau(boite("Caisse" + nom, *a, M["caisse"], parent=caisse), 0.004)
for i in range(6):
    liasse(f"LiasseC{i}", (-0.17 + 0.17 * (i % 3), -0.06 + 0.12 * (i // 3), 0.03 + 0.0), caisse, rz=random.uniform(-0.1, 0.1))
    liasse(f"LiasseC{i}h", (-0.17 + 0.17 * (i % 3), -0.06 + 0.12 * (i // 3), 0.085), caisse, rz=random.uniform(-0.1, 0.1))
couv = vide("Couvercle", (0, 0.2, 0.32), caisse)
biseau(boite("CouvercleP", -0.31, 0.31, -0.41, 0, 0, 0.035, M["caisse"], parent=couv), 0.004)
for x in (-0.24, 0.24):
    boite(f"Ferrure{x}", x - 0.02, x + 0.02, -0.412, -0.36, -0.01, 0.04, M["fer"], parent=couv)
moraillon = boite("Moraillon", -0.03, 0.03, -0.215, -0.2, 0.24, 0.32, M["fer"], parent=caisse)
cad1 = vide("Cadenas1", (0, -0.225, 0.22), caisse)
biseau(boite("Cad1Corps", -0.035, 0.035, -0.015, 0.015, -0.07, 0, M["laiton"], parent=cad1), 0.006)
courbe("Cad1Anse", [(-0.02, 0, 0), (-0.02, 0, 0.04), (0, 0, 0.055), (0.02, 0, 0.04), (0.02, 0, 0)], 0.006, M["acier"], parent=cad1)
# le couvercle se ferme, le cadenas apparait
cle(couv, "rotation_euler", 0, (R(-75), 0, 0)); cle(couv, "rotation_euler", t1 - 0.2, (R(-75), 0, 0))
cle(couv, "rotation_euler", t1 + 0.5, (0, 0, 0), "BOUNCE", "EASE_OUT")
pop(cad1, W("padlock") - 0.1, 0.3)
# probleme : on l'emporte (elle se souleve et file hors champ)
cle(caisse, "location", tvole - 1.2, (0, 0, 0))
cle(caisse, "location", tvole - 0.6, (0, 0, 0.45))
cle(caisse, "rotation_euler", tvole - 1.2, (0, 0, 0)); cle(caisse, "rotation_euler", tvole - 0.6, (R(4), R(-6), 0))
cle(caisse, "location", tvole + 0.9, (3.6, -0.8, 0.55))
visible(caisse, 0, tvole + 1.0)

# ------------------------------------------------------------------ 2. coffre en fer (avec porte)
ts1 = SO(1)
coffre = vide("Coffre", (0, 0, 0))
X0, X1, Y0, Y1, Z0, Z1, EP = -0.5, 0.5, -0.4, 0.4, 0.1, 1.1, 0.08
for nom, a in (("Fond", (X0, X1, Y1 - EP, Y1, Z0, Z1)), ("G", (X0, X0 + EP, Y0, Y1, Z0, Z1)), ("D", (X1 - EP, X1, Y0, Y1, Z0, Z1)),
               ("Bas", (X0, X1, Y0, Y1, Z0, Z0 + EP)), ("Haut", (X0, X1, Y0, Y1, Z1 - EP, Z1))):
    biseau(boite("Coffre" + nom, *a, M["fer"], parent=coffre), 0.012, 3)
for i, (x, y) in enumerate(((-0.42, -0.32), (0.42, -0.32), (-0.42, 0.32), (0.42, 0.32))):
    cylindre(f"Pied{i}", (x, y, 0.05), 0.045, 0.1, M["noir"], 16, parent=coffre)
for i in range(4):
    liasse(f"LiasseF{i}", (-0.2 + 0.14 * i, 0.15, Z0 + EP), coffre)
    liasse(f"LiasseF{i}b", (-0.2 + 0.14 * i, 0.15, Z0 + EP + 0.052), coffre)
# rivets sur les cotes
for i in range(7):
    for x in (X0 - 0.003, X1 + 0.003):
        sphere(f"Rivet{i}{x}", (x, -0.36 + 0.12 * i, Z1 - 0.04), 0.012, M["fer"], 1, parent=coffre)
# porte : charniere a gauche (x=-0.42, y=-0.4)
DX0, DX1, DZ0, DZ1, DEP = -0.42, 0.42, Z0 + EP, Z1 - EP, 0.12
porte = vide("Porte", (DX0, Y0, 0), coffre)
L_ = DX1 - DX0
biseau(boite("PorteCaisson", 0.004, L_ - 0.004, 0, DEP, DZ0 + 0.004, DZ1 - 0.004, M["porte"], parent=porte), 0.01, 3)
for z in (DZ0 + 0.12, DZ1 - 0.12):
    cylindre(f"Gond{z}", (DX0 - 0.0 - DX0, -0.02, z), 0.022, 0.12, M["fer"], 16, parent=porte)
# moraillon + cadenas (etape 2)
morail2 = boite("Moraillon2", L_ - 0.1, L_ + 0.06, -0.016, -0.004, 0.62, 0.68, M["fer"], parent=porte)
cad2 = vide("Cadenas2", (0.455, -0.435, 0.6), coffre)
biseau(boite("Cad2Corps", -0.05, 0.05, -0.02, 0.02, -0.1, 0, M["laiton"], parent=cad2), 0.008)
courbe("Cad2Anse", [(-0.03, 0, 0), (-0.03, 0, 0.055), (0, 0, 0.075), (0.03, 0, 0.055), (0.03, 0, 0)], 0.008, M["acier"], parent=cad2)
cylindre("Cad2Trou", (0, -0.021, -0.065), 0.008, 0.004, M["noir"], 12, axe="Y", parent=cad2)
visible(coffre, ts1 - 0.05)
pop(coffre, ts1 - 0.05, 0.45)

# ------------------------------------------------------------------ outils
def masse(nom, L=0.8):
    e = vide(nom)
    cylindre(nom + "M", (0, 0, -L / 2 + 0.1), 0.018, L, M["manche"], 12, parent=e)
    biseau(boite(nom + "T", -0.12, 0.12, -0.045, 0.045, -L - 0.045, -L + 0.045, M["fer"], parent=e), 0.01)
    return e
def pied_de_biche(nom):
    pts = [(0, 0, 0.75), (0, 0, 0.08), (0, 0.01, 0.03), (0, 0.04, 0.0), (0, 0.075, -0.005)]
    e = vide(nom); courbe(nom + "C", pts, 0.012, M["rouge"], parent=e).data.bevel_resolution = 2
    return e
def perceuse(nom):
    e = vide(nom)  # le foret pointe vers +Y, pointe a l'origine
    biseau(boite(nom + "Corps", -0.05, 0.05, -0.42, -0.2, -0.06, 0.06, M["jaune"], parent=e), 0.015)
    biseau(boite(nom + "Poignee", -0.04, 0.04, -0.36, -0.28, -0.26, -0.05, M["noir"], parent=e), 0.01)
    cylindre(nom + "Mandrin", (0, -0.19, 0), 0.03, 0.06, M["noir"], 16, axe="Y", parent=e)
    foret = vide(nom + "Rot", (0, -0.16, 0), e)
    cylindre(nom + "Foret", (0, 0.075, 0), 0.007, 0.15, M["acier"], 10, axe="Y", parent=foret)
    pointe = vide(nom + "Pointe", (0, 0.13, 0), foret)
    cylindre(nom + "Bout", (0, 0, 0), 0.0072, 0.04, M["acier"], 10, axe="Y", parent=pointe)
    return e, foret, pointe
def chalumeau(nom):
    e = vide(nom)  # buse vers +Y, bout a l'origine
    cylindre(nom + "Buse", (0, -0.12, 0), 0.008, 0.24, M["laiton"], 12, axe="Y", parent=e)
    cylindre(nom + "Poign", (0, -0.36, -0.02), 0.022, 0.26, M["laiton"], 16, axe="Y", parent=e)
    for k, z in enumerate((0.0, -0.045)):
        cylindre(nom + f"Tuyau{k}", (0, -0.6, z - 0.02), 0.009, 0.3, M["noir" if k else "rouge"], 10, axe="Y", parent=e)
    fl = cylindre(nom + "Flamme", (0, 0.055, 0), 0.001, 0.11, M["flamme"], 16, axe="Y", parent=e, r_haut=0.012)
    return e, fl
def pioche(nom, L=0.8):
    e = vide(nom)
    cylindre(nom + "M", (0, 0, -L / 2 + 0.1), 0.02, L + 0.15, M["manche"], 12, parent=e)
    courbe(nom + "Fer", [(0, -0.06, -L - 0.26), (0, 0.0, -L - 0.12), (0, 0.01, -L), (0, 0.0, -L + 0.12), (0, -0.04, -L + 0.24)], 0.016, M["fer"], parent=e)
    return e

def viser(ob, cible_):
    d = (Vector(cible_) - ob.location).normalized()
    ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = d.to_track_quat("-Z", "Y")

def frappes(ob, pivot, cible_, coups, leve=95, rebond=0.0):
    """l'outil (tete a -L sur -Z local) frappe 'cible_' aux instants 'coups'"""
    ob.location = pivot; ob.rotation_mode = "QUATERNION"
    d = (Vector(cible_) - Vector(pivot)).normalized()
    q = d.to_track_quat("-Z", "Y")
    ax = d.cross(Vector((0, 0, 1))).normalized()
    best = None
    for sg in (1, -1):
        qq = Quaternion(ax, sg * R(leve)) @ q
        z = (qq @ Vector((0, 0, -1))).z
        if best is None or z > best[0]: best = (z, qq)
    qh = best[1]
    qr = Quaternion(ax, (1 if (Quaternion(ax, R(leve)) @ q) == qh else -1) * R(rebond)) @ q if rebond else q
    cle(ob, "rotation_quaternion", 0, qh)
    for t in coups:
        cle(ob, "rotation_quaternion", t - 0.5, qh); cle(ob, "rotation_quaternion", t, q, "QUAD", "EASE_IN")
        cle(ob, "rotation_quaternion", t + 0.3, qh.slerp(q, 0.75))

def etincelles(nom, org, t0, t1, n=14, dirv=(0, -1, 0.4), v=2.2, periode=0.45):
    """gerbe d'etincelles (petites spheres emissives) entre t0 et t1"""
    for i in range(n):
        sp = sphere(f"{nom}{i}", org, 0.004, M["etinc"], 1)
        sp.scale = (1, 1, 1)
        d = Vector(dirv).normalized()
        k0 = random.uniform(0, periode)
        t = t0 + k0
        cle(sp, "scale", 0, (0, 0, 0)); cle(sp, "scale", t0, (0, 0, 0))
        while t < t1:
            vv = (d + Vector((random.uniform(-0.8, 0.8), random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.6)))).normalized() * v * random.uniform(0.6, 1.2)
            dur = periode * random.uniform(0.7, 1.0)
            for j in range(4):
                u = j / 3 * dur
                p = Vector(org) + vv * u + Vector((0, 0, -4.9 * u * u))
                cle(sp, "location", t + u, tuple(p), "LINEAR")
            cle(sp, "scale", t - 0.01, (0, 0, 0), "CONSTANT"); cle(sp, "scale", t, (1, 1, 1), "CONSTANT")
            cle(sp, "scale", t + dur, (0, 0, 0), "CONSTANT")
            t += dur + random.uniform(0.0, 0.1)

# ---- probleme 2 : coup de masse, le cadenas tombe
tp2 = P(2); tcoup = W("blow"); tparti = W("gone")
PIV = Vector((0.85, -1.0, 1.05)); CIB = Vector((0.455, -0.45, 0.6))
m1 = masse("Masse", (CIB - PIV).length)
frappes(m1, PIV, CIB, [tcoup, tparti])
visible(m1, tp2 - 0.1, SO(2) + 0.2)
# le cadenas tombe au 2e coup
cle(cad2, "location", tparti, (0.455, -0.435, 0.6))
cle(cad2, "location", tparti + 0.45, (0.62, -0.75, 0.05), "QUAD", "EASE_IN")
cle(cad2, "rotation_euler", tparti, (0, 0, 0)); cle(cad2, "rotation_euler", tparti + 0.45, (R(80), R(30), R(40)))
visible(cad2, 0, SO(2) + 0.1)
visible(morail2, 0, SO(2) + 0.1)
etincelles("EtMasse", (0.455, -0.45, 0.58), tcoup, tcoup + 0.25, n=8)
etincelles("EtMasse2", (0.455, -0.45, 0.58), tparti, tparti + 0.25, n=8)

# ------------------------------------------------------------------ 3. serrure a l'interieur
ts2 = SO(2); tin = W("inside")
roue = vide("Volant", (0.42, -0.012, 0.62), porte); roue.rotation_euler = (R(90), 0, 0)
cylindre("VolantMoyeu", (0, 0, 0), 0.035, 0.04, M["acier"], 24, parent=roue)
for k in range(4):
    a = k * math.pi / 2
    barres("Rayon%d" % k, [((0, 0, 0), (0.11 * math.cos(a), 0.11 * math.sin(a), 0))], 0.008, M["acier"], parent=roue)
    sphere("Bouton%d" % k, (0.11 * math.cos(a), 0.11 * math.sin(a), 0), 0.018, M["acier"], 2, parent=roue)
cad = vide("Cadran", (0.42, -0.006, 0.84), porte); cad.rotation_euler = (R(90), 0, 0)
cylindre("CadranDisque", (0, 0, 0), 0.05, 0.02, M["noir"], 32, parent=cad)
cylindre("CadranBord", (0, 0, -0.004), 0.058, 0.012, M["acier"], 32, parent=cad)
for k in range(10):
    a = k * TAU / 10
    boite("Grad%d" % k, -0.002 + 0.04 * math.cos(a), 0.002 + 0.04 * math.cos(a), -0.002 + 0.04 * math.sin(a), 0.002 + 0.04 * math.sin(a), 0.0, 0.012, M["cadran"], parent=cad)
boitier = biseau(boite("BoitierSerrure", 0.3, 0.54, 0.035, 0.09, 0.66, 0.92, M["laiton"], parent=porte), 0.006)
pene_c = vide("Mecanisme", (0.42, 0.06, 0.62), porte)
for k in range(3):
    cylindre("Engrenage%d" % k, (-0.06 + 0.06 * k, 0, 0.18), 0.028, 0.008, M["acier"], 16, axe="Y", parent=pene_c)
for o in (roue, cad):
    pop(o, ts2 + 0.2, 0.4)
visible(boitier, ts2); visible(pene_c, ts2)
for o in (boitier, pene_c): visible(o, ts2)
# la masse rebondit sur la porte
tm2 = W("hammer", 1)
CIB2 = Vector((0.6, -0.42, 0.62))
m2 = masse("Masse2", (CIB2 - PIV).length)
frappes(m2, PIV, CIB2, [tm2])
visible(m2, tm2 - 0.6, tm2 + 0.6)
rayons_x(XR, tin - 0.2, P(3) - 0.1)

# ---- probleme 3 : pied-de-biche, la porte s'ouvre de force
tp3 = P(3); tpied = W("crowbar"); tbend = W("bends")
pb = pied_de_biche("PiedBiche")
pb.location = (0.44, -0.62, 0.62); pb.rotation_euler = (R(-90), 0, R(-15))
cle(pb, "location", tpied - 0.3, (0.6, -0.95, 0.62)); cle(pb, "location", tpied + 0.3, (0.45, -0.47, 0.62))
cle(pb, "rotation_euler", tpied + 0.3, (R(-80), 0, R(-15)))
cle(pb, "rotation_euler", tbend + 0.7, (R(-80), 0, R(-70)))
cle(pb, "location", tbend + 0.7, (0.38, -0.6, 0.62))
visible(pb, tpied - 0.35, SO(3) + 0.1)
cle(porte, "rotation_euler", tbend - 0.1, (0, 0, 0))
cle(porte, "rotation_euler", tbend + 0.7, (0, 0, R(-24)))
cle(porte, "rotation_euler", SO(3) - 0.05, (0, 0, R(-24)))
cle(porte, "rotation_euler", SO(3) + 0.5, (0, 0, 0), "QUAD", "EASE_IN_OUT")

# ------------------------------------------------------------------ 4. penes sur les 4 cotes
ts3 = SO(3); tshoot = W("shoot")
penes = []
def pene(nom, p0, p1, axe):
    c = cylindre(nom, p0, 0.022, 0.16, M["acier"], 16, axe=axe, parent=porte)
    cle(c, "location", tshoot - 0.05, p0); cle(c, "location", tshoot + 0.35, p1, "BACK", "EASE_OUT")
    visible(c, ts3 - 0.2); penes.append(c)
for z in (0.32, 0.62, 0.9):
    pene(f"PeneD{z}", (L_ - 0.1, 0.06, z), (L_ + 0.06, 0.06, z), "X")
    pene(f"PeneG{z}", (0.1, 0.06, z), (-0.06, 0.06, z), "X")
for x in (0.22, 0.62):
    pene(f"PeneH{x}", (x, 0.06, DZ1 - 0.1), (x, 0.06, DZ1 + 0.06), "Z")
    pene(f"PeneB{x}", (x, 0.06, DZ0 + 0.1), (x, 0.06, DZ0 - 0.06), "Z")
rayons_x(XR, ts3 + 0.2, W("cannot") - 0.3)
# le pied-de-biche reessaie : rien ne bouge
pb2 = pied_de_biche("PiedBiche2"); pb2.rotation_euler = (R(-80), 0, R(-15))
cle(pb2, "location", W("cannot") - 0.6, (0.6, -0.95, 0.62)); cle(pb2, "location", W("cannot") - 0.1, (0.45, -0.47, 0.62))
cle(pb2, "rotation_euler", W("cannot") - 0.1, (R(-80), 0, R(-15)))
cle(pb2, "rotation_euler", W("cannot") + 0.3, (R(-80), 0, R(-30)))
cle(pb2, "rotation_euler", W("cannot") + 0.5, (R(-80), 0, R(-15)))
cle(pb2, "rotation_euler", W("cannot") + 0.8, (R(-80), 0, R(-32)))
cle(pb2, "rotation_euler", W("cannot") + 1.0, (R(-80), 0, R(-15)))
visible(pb2, W("cannot") - 0.65, P(4) + 0.1)

# ---- probleme 4 : la perceuse
tp4 = P(4); tdr = W("drill")
dr, foret, pointe = perceuse("Perceuse")
cle(dr, "location", tdr - 0.4, (0.55, -0.95, 0.42)); cle(dr, "location", tdr + 0.3, (0.55, -0.415, 0.42))
cle(dr, "location", SO(4) + 0.6, (0.55, -0.405, 0.42))
cle(foret, "rotation_euler", tdr, (0, 0, 0), "LINEAR")
cle(foret, "rotation_euler", W("break") + 0.1, (0, 400.0, 0), "LINEAR")
visible(dr, tdr - 0.45, P(5) + 0.1)
etincelles("EtPerce", (0.55, -0.41, 0.42), tdr + 0.3, W("hardened") + 0.2, n=12, v=1.6)

# ------------------------------------------------------------------ 5. plaque d'acier trempe
ts4 = SO(4); thard = W("hardened"); tbrk = W("break")
plq = biseau(boite("PlaqueTrempe", 0.04, L_ - 0.04, 0.014, 0.032, DZ0 + 0.04, DZ1 - 0.04, M["trempe"], parent=porte), 0.004)
cle(plq, "location", thard - 0.1, (0, 0, 0.9)); cle(plq, "location", thard + 0.5, (0, 0, 0), "QUAD", "EASE_OUT")
visible(plq, thard - 0.1)
rayons_x(XR, ts4 + 0.1, P(5) - 0.1)
# le bout du foret casse et tombe
cle(pointe, "location", tbrk, (0, 0.13, 0))
cle(pointe, "location", tbrk + 0.6, (0.0, 0.05, -0.4), "QUAD", "EASE_IN")
cle(pointe, "rotation_euler", tbrk, (0, 0, 0)); cle(pointe, "rotation_euler", tbrk + 0.6, (R(120), R(40), 0))
cle(dr, "location", tbrk + 0.1, (0.55, -0.405, 0.42)); cle(dr, "location", tbrk + 0.5, (0.6, -0.65, 0.4))

# ---- probleme 5 : chalumeau
tp5 = P(5); tto = W("torch")
ch, fl = chalumeau("Chalumeau")
ch.rotation_euler = (R(8), 0, 0)
cle(ch, "location", tto - 0.4, (0.25, -0.95, 0.5)); cle(ch, "location", tto + 0.3, (0.25, -0.545, 0.5))
visible(ch, tto - 0.45, W("spreads") + 1.6)
tache = cylindre("TacheChaude", (0.25 - DX0, -0.002, 0.5), 0.05, 0.004, M["chaud"], 32, axe="Y", parent=porte)
cle_emission(M["chaud"], 0, 0.0); cle_emission(M["chaud"], tto + 0.3, 0.0); cle_emission(M["chaud"], SO(5) - 0.2, 9.0)
cle(tache, "scale", tto + 0.3, (0.3, 0.3, 1)); cle(tache, "scale", SO(5) - 0.2, (1.4, 1.4, 1))
etincelles("EtTorche", (0.25, -0.41, 0.5), tto + 0.4, W("spreads") + 0.6, n=14, v=1.4)

# ------------------------------------------------------------------ 6. couche de cuivre
ts5 = SO(5); tcu = W("copper", 1); tsp = W("spreads")
cuiv = biseau(boite("PlaqueCuivre", 0.04, L_ - 0.04, 0.034, 0.05, DZ0 + 0.04, DZ1 - 0.04, M["cuivre"], parent=porte), 0.004)
cle(cuiv, "location", tcu - 0.1, (0, 0, 0.9)); cle(cuiv, "location", tcu + 0.5, (0, 0, 0), "QUAD", "EASE_OUT")
visible(cuiv, tcu - 0.1)
# la chaleur s'etale et s'eteint
cle(tache, "scale", tsp - 0.1, (1.4, 1.4, 1)); cle(tache, "scale", tsp + 1.5, (3.5, 3.5, 1))
visible(tache, tto + 0.25, P(6) - 0.1)
cle_emission(M["chaud"], tsp - 0.1, 9.0); cle_emission(M["chaud"], tsp + 1.5, 0.6); cle_emission(M["chaud"], P(6), 0.0)
cle(fl, "scale", tto + 0.2, (0, 0, 0)); cle(fl, "scale", tto + 0.35, (1, 1, 1))
rayons_x(XR, ts5 + 0.1, P(6) - 0.1)

# ---- probleme 6 : on menace le directeur -> il ouvre (cle + volant)
tp6 = P(6); tmen = W("threatens")
cle_cle = vide("CleDirecteur", (0.42 + 0.0, -0.5, 0.84))
cle_cle.rotation_euler = (R(90), 0, 0)
cylindre("CleTige", (0, 0, 0.05), 0.004, 0.1, M["laiton"], 10, parent=cle_cle)
cylindre("CleTete", (0, 0, 0.12), 0.022, 0.006, M["laiton"], 20, axe="X", parent=cle_cle)
courbe("Anneau", [(0.022 * math.cos(a), 0.0, 0.16 + 0.022 * math.sin(a)) for a in [k * TAU / 16 for k in range(17)]], 0.003, M["acier"], parent=cle_cle)
cle(cle_cle, "location", tmen, (0.42, -0.6, 0.84)); cle(cle_cle, "location", tmen + 0.6, (0.42, -0.42, 0.84))
cle(cle_cle, "location", W("instead") + 0.2, (0.42, -0.42, 0.84))
cle(cle_cle, "rotation_euler", W("instead") - 0.1, (R(90), 0, 0)); cle(cle_cle, "rotation_euler", W("instead") + 0.3, (R(90), R(90), 0))
visible(cle_cle, tmen - 0.05, W("pointless") + 0.6)

# ------------------------------------------------------------------ 7. serrure a horloge
ts6 = SO(6); tclk = W("clocks"); t8 = W("eight")
hor = vide("Horloges", (0.42, DEP + 0.002, 0.42), porte)
biseau(boite("HorlogeBoite", -0.3, 0.3, 0, 0.05, -0.11, 0.11, M["laiton"], parent=hor), 0.008)
aig = []
for k in range(3):
    x = -0.19 + 0.19 * k
    c = vide(f"Horloge{k}", (x, -0.004, 0), hor); c.rotation_euler = (R(90), 0, 0)
    cylindre(f"HorlogeFace{k}", (0, 0, 0), 0.075, 0.006, M["cadran"], 32, parent=c)
    for j in range(12):
        a = j * TAU / 12
        boite(f"HTrait{k}{j}", 0.062 * math.cos(a) - 0.003, 0.062 * math.cos(a) + 0.003, 0.062 * math.sin(a) - 0.003, 0.062 * math.sin(a) + 0.003, 0.003, 0.006, M["noir"], parent=c)
    hh = vide(f"Heure{k}", (0, 0, 0.007), c); boite(f"HeureA{k}", -0.003, 0.003, 0, 0.04, 0, 0.003, M["noir"], parent=hh)
    mm = vide(f"Minute{k}", (0, 0, 0.01), c); boite(f"MinuteA{k}", -0.002, 0.002, 0, 0.06, 0, 0.003, M["rouge"], parent=mm)
    # aiguilles : la nuit avance jusqu'a 8 h
    cle(hh, "rotation_euler", tclk, (0, 0, -R(30 * 11)), "LINEAR"); cle(hh, "rotation_euler", t8 + 0.6, (0, 0, -R(30 * 8) - TAU), "QUAD", "EASE_OUT")
    cle(mm, "rotation_euler", tclk, (0, 0, 0), "LINEAR"); cle(mm, "rotation_euler", t8 + 0.6, (0, 0, -TAU * 9), "QUAD", "EASE_OUT")
visible(hor, ts6 + 0.1)
rayons_x(XR + [xray(M["trempe"]), xray(M["cuivre"])], ts6 + 0.2, W("even") - 0.1, bas=0.14)
alpha(xray(M["trempe"]), 0, 1.0); alpha(xray(M["cuivre"]), 0, 1.0)
# le directeur essaie : le volant force puis bloque, voyant rouge
voyant = sphere("Voyant", (0.72, -0.012, 0.94), 0.014, M["led_r"], 2, parent=porte)
visible(voyant, ts6)
te = W("even")
for k, d in enumerate((0, 0.5, 1.0)):
    cle(roue, "rotation_euler", te + d, (R(90), 0, 0)); cle(roue, "rotation_euler", te + d + 0.2, (R(90), 0, R(-14)))
cle(roue, "rotation_euler", te + 1.45, (R(90), 0, 0))
cle_emission(M["led_r"], 0, 0); cle_emission(M["led_r"], te + 0.15, 0); cle_emission(M["led_r"], te + 0.25, 12)
cle_emission(M["led_r"], P(7) - 0.2, 12); cle_emission(M["led_r"], P(7), 0)

# ---- probleme 7 : il creuse a travers la paroi
tp7 = P(7); tdig = W("digs")
PIV3 = Vector((1.3, 0.25, 1.25)); CIB3 = Vector((X1 + 0.01, 0.0, 0.62))
pio = pioche("Pioche", (CIB3 - PIV3).length)
HP = [P(7) + 0.7 + 0.75 * k for k in range(20) if P(7) + 0.7 + 0.75 * k < SO(7) - 0.3]
frappes(pio, PIV3, CIB3, HP)
visible(pio, tp7 + 0.3, SO(7) - 0.05)
trou = vide("TrouParoi", (X1 + 0.002, 0.0, 0.62))
me = bpy.data.meshes.new("TrouM"); bm = bmesh.new()
pts = [(0.0, 0.16 * math.cos(a) * random.uniform(0.75, 1.15), 0.14 * math.sin(a) * random.uniform(0.75, 1.15)) for a in [k * TAU / 18 for k in range(18)]]
bm.faces.new([bm.verts.new(p) for p in pts]); bm.to_mesh(me); bm.free()
nouveau("TrouNoir", me, M["noir"], trou)
cle(trou, "scale", 0, (1, 0, 0), "CONSTANT")
for k, tt in enumerate(HP[1:]):
    e_ = min(1.0, 0.3 + 0.7 * (k + 1) / max(1, len(HP) - 1))
    cle(trou, "scale", tt, (1, e_, e_), "CONSTANT")
visible(trou, HP[1] - 0.05, SO(7) - 0.05)
etincelles("EtPioche", (X1 + 0.03, 0.0, 0.62), HP[0], HP[-1] + 0.3, n=10, dirv=(1, 0, 0.5), v=1.8)

# ------------------------------------------------------------------ salle B : la chambre forte moderne
OX = 40.0
ts7 = SO(7)
def bx(nom, x0, x1, y0, y1, z0, z1, m): return boite(nom, OX + x0, OX + x1, y0, y1, z0, z1, m)
bx("SolB", -8, 8, -8, 8, -0.1, 0, M["sol_b"])
# murs de 1 m (interieur x[-3,3] y[-2.5,3]) ; mur avant avec la porte ronde (y[-3.5,-2.5])
murs = [bx("MurBG", -4, -3, -2.5, 3, 0, 3, M["beton"]), bx("MurBF", -4, 4, 3, 4, 0, 3, M["beton"])]
md = bx("MurBD", 3, 4, -2.5, 3, 0, 3, M["beton"])
# mur avant : deux morceaux + linteau autour de l'ouverture ronde (r 1.15, centre z 1.3, x 0)
bmw = bmesh.new()
mw = bpy.data.meshes.new("MurAvant")
nseg = 48
for sens in (-1, 1):
    pass
avant = []
def mur_perce(nom, y0, y1, xc, zc, r, xa, xb, za, zb):
    """mur rectangulaire perce d'un trou rond (grille radiale)"""
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    N = 48
    def anneau(y):
        ins = [bm.verts.new((OX + xc + r * math.cos(k * TAU / N), y, zc + r * math.sin(k * TAU / N))) for k in range(N)]
        out = []
        for k in range(N):
            a = k * TAU / N; c, sn = math.cos(a), math.sin(a)
            tx = (xb - xc) / c if c > 1e-6 else ((xa - xc) / c if c < -1e-6 else 1e9)
            tz = (zb - zc) / sn if sn > 1e-6 else ((za - zc) / sn if sn < -1e-6 else 1e9)
            tt = min(tx, tz)
            out.append(bm.verts.new((OX + xc + tt * c, y, zc + tt * sn)))
        return ins, out
    i0, o0 = anneau(y0); i1, o1 = anneau(y1)
    for k in range(N):
        j = (k + 1) % N
        bm.faces.new((i0[k], i0[j], o0[j], o0[k])); bm.faces.new((i1[k], o1[k], o1[j], i1[j]))
        bm.faces.new((i0[k], i1[k], i1[j], i0[j])); bm.faces.new((o0[k], o0[j], o1[j], o1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return nouveau(nom, me, M["beton"])
mav = bx("MurAvantB", -4, 4, -3.5, -2.5, 0, 3, M["beton"])
perc = cylindre("Percage", (OX, -3.0, 1.3), 1.18, 1.4, M["noir"], 96, axe="Y"); perc.hide_render = True; perc.hide_viewport = True
bo = mav.modifiers.new("Trou", "BOOLEAN"); bo.object = perc; bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
# armatures dans le mur droit (visibles en rayons X)
arm = vide("Armatures", (OX, 0, 0))
segs = []
for x in (3.2, 3.8):
    for z in [0.25 + 0.5 * k for k in range(6)]:
        segs.append(((x, -3.4, z), (x, 3.9, z)))
    for y in [-3.3 + 0.5 * k for k in range(15)]:
        segs.append(((x, y, 0.1), (x, y, 2.9)))
barres("Armature", segs, 0.018, M["fer_beton"], 6, parent=arm)
md.data.materials.clear(); md.data.materials.append(M["beton"])
# coffres individuels sur le mur du fond
casiers = vide("Casiers", (OX, 2.98, 0))
for i in range(10):
    for j in range(7):
        x = -2.7 + 0.54 * i; z = 0.35 + 0.34 * j
        biseau(boite(f"Casier{i}{j}", x, x + 0.5, -0.05, 0.0, z, z + 0.3, M["acier"], parent=casiers), 0.004)
        cylindre(f"CasierSerr{i}{j}", (x + 0.25, -0.055, z + 0.15), 0.012, 0.01, M["laiton"], 12, axe="Y", parent=casiers)
# eclairage salle B
LB = [lumiere("NeonB1", "AREA", (OX - 1.2, 0.3, 2.95), 280, (0.92, 0.96, 1.0), 2.2, (0, 0, 0)),
      lumiere("NeonB2", "AREA", (OX + 1.2, 0.3, 2.95), 280, (0.92, 0.96, 1.0), 2.2, (0, 0, 0)),
      lumiere("ExtB", "AREA", (OX + 2, -6, 10), 2500, (0.9, 0.95, 1.0), 10.0)]
viser(LB[2], (OX, 0, 0))
plafB = bx("PlafondB", -4, 4, -3.5, 4, 3, 3.3, M["beton"])
visible(plafB, SO(8) - 0.05)
lune = lumiere("Lune", "AREA", (OX + 9, -4, 5), 0, (0.45, 0.55, 1.0), 4.0); viser(lune, (OX + 4, -0.5, 1.2))
# le coffre en fer est la, au centre (rappel)
# porte ronde (charniere a droite, x=+1.25, y=-3.5)
pr = vide("PorteRonde", (OX + 1.25, -3.5, 1.3))
PR_ep = 0.55
disque = cylindre("PorteDisque", (-1.25, PR_ep / 2 - 0.05, 0), 1.14, PR_ep, M["porte"], 64, axe="Y", parent=pr)
biseau(disque, 0.03, 3)
for k in range(16):
    a = k * TAU / 16
    cylindre(f"PRpene{k}", (-1.25 + 1.0 * math.cos(a), PR_ep / 2 - 0.05, 1.0 * math.sin(a)), 0.05, PR_ep + 0.06, M["acier"], 16, axe="Y", parent=pr)
pv = vide("PRvolant", (-1.25, -0.08, 0), pr); pv.rotation_euler = (R(90), 0, 0)
for k in range(3):
    a = k * TAU / 3
    barres(f"PRrayon{k}", [((0, 0, 0), (0.42 * math.cos(a), 0.42 * math.sin(a), 0))], 0.025, M["acier"], parent=pv)
    sphere(f"PRbout{k}", (0.42 * math.cos(a), 0.42 * math.sin(a), 0), 0.04, M["acier"], 2, parent=pv)
cylindre("PRmoyeu", (0, 0, 0), 0.12, 0.1, M["acier"], 32, parent=pv)
biseau(boite("PRcharniere", -0.12, 0.12, -0.3, 0.2, -0.35, 0.35, M["porte"], parent=pr), 0.02)
# la porte est ouverte (tournee vers l'exterieur) puis se ferme a la fin
tshut = W("shut", 2)
cle(pr, "rotation_euler", 0, (0, 0, R(-105)))
cle(pr, "rotation_euler", W("swing") - 0.1, (0, 0, R(-105)))
cle(pr, "rotation_euler", tshut + 0.6, (0, 0, 0), "QUAD", "EASE_IN_OUT")
cle(pv, "rotation_euler", tshut + 0.6, (R(90), 0, 0)); cle(pv, "rotation_euler", tshut + 1.6, (R(90), 0, R(-180)))
rayons_x([XB], W("walls", 1) - 0.1, W("quietly") - 0.2, bas=0.12)

# ---- probleme 8 : la nuit, on creuse en silence
tp8 = P(8); tq = W("quietly")
PIV4 = Vector((OX + 4.9, -0.9, 2.0)); CIB4 = Vector((OX + 4.01, -0.5, 1.3))
pio2 = pioche("Pioche2", (CIB4 - PIV4).length)
frappes(pio2, PIV4, CIB4, [tp8 + 0.8 + 0.9 * k for k in range(6)])
visible(pio2, tp8 + 0.1, W("police") + 1.5)
trou2 = cylindre("Trou2", (OX + 4.005, -0.5, 1.3), 0.25, 0.01, M["noir"], 18, axe="X")
cle(trou2, "scale", tp8 + 0.8, (0, 0, 0)); cle(trou2, "scale", W("microphones"), (1, 1, 1))
# lumieres : nuit bleutee
nuit = [(LB[0], 280), (LB[1], 280), (LB[2], 900)]
for l, e in nuit:
    cle(l.data, "energy", tp8 - 0.3, e); cle(l.data, "energy", tp8 + 0.3, e * 0.18)
    cle(l.data, "color", tp8 - 0.3, (0.92, 0.96, 1.0)); cle(l.data, "color", tp8 + 0.3, (0.45, 0.55, 1.0))

cle(lune.data, "energy", tp8 - 0.3, 0); cle(lune.data, "energy", tp8 + 0.3, 1200)
# ------------------------------------------------------------------ 9. micros et capteurs, alarme
ts8 = SO(8); tmic = W("microphones"); tvib = W("vibration"); tal = W("alarm")
capteurs = []
for i, (x, y, z, rz) in enumerate(((2.97, -1.5, 1.4, R(90)), (2.97, 1.0, 1.0, R(90)), (2.97, 2.3, 2.2, R(90)),
                                   (-2.97, 0.5, 1.6, R(-90)), (0.8, 2.97, 2.65, 0), (-1.8, 2.97, 2.65, 0))):
    c = vide(f"Capteur{i}", (OX + x, y, z)); c.rotation_euler = (R(90), 0, rz + R(90))
    cylindre(f"CapteurC{i}", (0, 0, 0), 0.12, 0.05, M["noir"], 24, parent=c)
    cylindre(f"CapteurG{i}", (0, 0, 0.026), 0.09, 0.004, M["acier"], 24, parent=c)
    sphere(f"CapteurLed{i}", (0, 0, 0.03), 0.025, M["led_v"], 2, parent=c)
    pop(c, tmic + 0.15 * i, 0.35); capteurs.append(c)
cle_emission(M["led_v"], 0, 0); cle_emission(M["led_v"], tmic, 0); cle_emission(M["led_v"], tmic + 0.5, 15)
cle_emission(M["led_v"], tal - 0.1, 15); cle_emission(M["led_v"], tal, 0)
# ondes de vibration depuis le point d'impact
for k in range(4):
    o = bpy.data.meshes.new(f"OndeM{k}"); bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, segments=64, radius=1.0)
    bm.to_mesh(me := o); bm.free()
    on = nouveau(f"Onde{k}", o, M["onde"]); on.location = (OX + 3.0, -0.5, 1.3); on.rotation_euler = (0, R(90), 0)
    md_ = on.modifiers.new("Ep", "WIREFRAME"); md_.thickness = 0.03
    t0 = tvib - 0.3 + 0.45 * k
    cle(on, "scale", t0, (0.05, 0.05, 0.05)); cle(on, "scale", t0 + 1.2, (3.5, 3.5, 3.5), "LINEAR")
    visible(on, t0, t0 + 1.2)
cle_emission(M["onde"], 0, 0); cle_emission(M["onde"], tvib - 0.35, 0); cle_emission(M["onde"], tvib - 0.2, 6)
# alarme : gyrophares rouges et bleus
gyro = []
for i, (x, y, rgb) in enumerate(((-2.4, 2.6, (1, 0.05, 0.02)), (2.4, 2.6, (1, 0.05, 0.02)), (0, -2.3, (0.1, 0.3, 1.0)))):
    l = lumiere(f"Gyro{i}", "SPOT", (OX + x, y, 2.85), 0, rgb, 0.05, (R(70), 0, 0))
    l.data.spot_size = R(55)
    cle(l.data, "energy", tal - 0.05, 0)
    tt = tal
    while tt < DUREE:
        cle(l.data, "energy", tt, 0 if i < 2 else 0, "CONSTANT")
        cle(l.data, "energy", tt + (0.25 if i == 2 else 0.0), 1500, "CONSTANT")
        cle(l.data, "energy", tt + 0.25 + (0.25 if i == 2 else 0.0), 0, "CONSTANT")
        tt += 0.5
        if tt > Wc("And", 1) - 0.3: break
    l.rotation_mode = "XYZ"
    cle(l, "rotation_euler", tal, (R(70), 0, 0), "LINEAR"); cle(l, "rotation_euler", Wc("And", 1), (R(70), 0, TAU * 6), "LINEAR")
    gyro.append(l)
for l, e in nuit:
    cle(l.data, "energy", Wc("And", 1) - 0.3, e * 0.18); cle(l.data, "energy", Wc("And", 1) + 0.3, e)
    cle(l.data, "color", Wc("And", 1) - 0.3, (0.45, 0.55, 1.0)); cle(l.data, "color", Wc("And", 1) + 0.3, (0.92, 0.96, 1.0))

# ------------------------------------------------------------------ camera : plans fixes au rythme du recit
cam, cible = camera(30)
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6; cam.data.dof.focus_object = cible
cam.data.clip_start = 0.02
C0 = Vector((0, 0, 0))
PLANS = [
    (0.0,            (0.9, -2.1, 1.15), (0, 0, 0.2), 32, "c"),     # l'argent dans la caisse
    (W("padlock") - 0.4, (0.35, -0.95, 0.5), (0, -0.2, 0.2), 38, "g"),   # zoom cadenas
    (P(1),           (0.6, -4.2, 1.6), (1.0, 0, 0.35), 26, "c"),   # on l'emporte (large)
    (SO(1),          (1.3, -3.0, 1.5), (0, 0, 0.6), 30, "c"),      # coffre en fer
    (P(2),           (1.9, -2.2, 1.1), (0.3, -0.3, 0.65), 30, "c"),   # la masse
    (SO(2),          (0.15, -2.1, 0.75), (0.05, -0.3, 0.62), 32, "c"),  # serrure a l'interieur (face)
    (P(3),           (1.5, -1.6, 0.95), (0.35, -0.4, 0.62), 32, "c"),   # pied-de-biche
    (SO(3),          (0.25, -2.4, 0.8), (0.0, -0.3, 0.6), 30, "c"),    # penes (face)
    (P(4),           (2.0, -1.05, 0.8), (0.5, -0.55, 0.45), 32, "c"),   # perceuse
    (SO(4),          (1.2, -1.15, 0.95), (0.3, -0.35, 0.55), 30, "g"),  # plaque trempee (3/4)
    (P(5),           (1.25, -1.5, 0.7), (0.2, -0.42, 0.5), 34, "c"),   # chalumeau
    (SO(5),          (1.2, -1.15, 0.95), (0.25, -0.35, 0.55), 30, "c"),  # cuivre
    (P(6),           (0.6, -1.3, 0.95), (0.4, -0.4, 0.75), 36, "c"),   # cle du directeur
    (SO(6),          (0.25, -1.45, 0.55), (0.05, -0.32, 0.45), 32, "c"),  # horloges
    (W("even"),      (0.7, -1.45, 0.95), (0.3, -0.4, 0.7), 32, "g"),   # le volant bloque
    (P(7),           (2.5, 0.9, 1.35), (0.45, -0.05, 0.6), 30, "c"),        # la pioche sur la paroi
    (SO(7),          (OX + 7.5, -11.0, 8.5), (OX, 0, 0.6), 30, "c"),   # la chambre forte (vue d'ensemble)
    (W("concrete"),  (OX + 6.2, -5.0, 4.6), (OX + 3.3, 0.3, 1.2), 30, "g"),   # murs de 1 m, armatures
    (P(8),           (OX + 9.0, -6.0, 3.0), (OX + 4.2, -0.4, 1.3), 28, "c"),   # dehors, la nuit
    (SO(8),          (OX - 1.0, -1.8, 2.0), (OX + 2.5, 0.6, 1.5), 24, "c"),    # capteurs
    (W("alarm"),     (OX - 1.6, -2.0, 2.2), (OX + 0.8, 1.5, 1.4), 22, "g"),
    (Wc("And", 1),    (OX - 0.6, 1.6, 1.5), (OX + 0.0, -3.4, 1.3), 24, "c"),   # la porte de 20 t se ferme
]
TR = 0.7
def cam_set(t, p, v, lens):
    cle(cam, "location", t, p); cle(cible, "location", t, v)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f(t))
prev = None
for i, (t, p, v, lens, mode) in enumerate(PLANS):
    p = Vector(p); v = Vector(v)
    if prev is None:
        cam_set(t, p, v, lens)
    elif mode == "c":
        cam_set(t - 1 / 24, *prev)
        cam_set(t, p, v, lens)
    else:
        cam_set(t, *prev); cam_set(t + TR, p, v, lens)
    prev = (p, v, lens)
cam_set(DUREE, *prev)
for ob in (cam, cible, cam.data):
    for fc in _fcurves(ob):
        for k in fc.keyframe_points:
            k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
        fc.update()
# coupes nettes : constante sur la cle juste avant
for (t, *_r, mode) in PLANS[1:]:
    if mode != "c": continue
    for ob in (cam, cible, cam.data):
        for fc in _fcurves(ob):
            for k in fc.keyframe_points:
                if abs(k.co.x - f(t - 1 / 24)) < 0.5: k.interpolation = "CONSTANT"

# ------------------------------------------------------------------ rendu
for o in bpy.data.objects:
    if o.type == "LIGHT": o.visible_camera = False
if REAL:
    w = realiste.ciel_hdri(0.25)
    N, L = w.node_tree.nodes, w.node_tree.links
    bg = N["Background"]; lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader")
    sombre = N.new("ShaderNodeBackground"); sombre.inputs[0].default_value = (0.01, 0.01, 0.012, 1)
    outp = N["World Output"]
    L.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(sombre.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], outp.inputs["Surface"])
rendu(s, 16)
s.cycles.blur_glossy = 1.0
s.render.motion_blur_shutter = 0.35
lancer(s, os.path.join(ICI, "apercu"))

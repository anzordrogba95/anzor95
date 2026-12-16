"""Video 'How do you build a diesel engine' : feu, cylindre+piston, bielle+vilebrequin, 4 cylindres,
compression (500 degres) + injection, soupapes + arbre a cames, refroidissement, turbo, volant, peinture.
python scene_moteur.py [--test 1,5,9] [--range 1:1191] [--out DOSSIER]"""
import sys, math, random, json, os
sys.path.insert(0, "/home/user/outils")
import bpy, bmesh
from mathutils import Vector
from commun import *
from commun import _fcurves
R = math.radians
TAU = 2 * math.pi
ICI = os.path.dirname(os.path.abspath(__file__))

MOTS = json.load(open(os.path.join(ICI, "mots.json")))
def T(mot, n=1):
    k = 0
    for w in MOTS:
        if w["mot"].lower().strip(".,!?…:").startswith(mot.lower()):
            k += 1
            if k == n:
                return w["debut"]
    raise KeyError(mot)

DUREE = 50.2
s = init(DUREE, graine=17)
REAL = os.environ.get("REALISTE") == "1"
if REAL:
    import realiste
    realiste.REMPLACE["SolUsine"] = lambda m: realiste._pbr(m, "concrete_floor_worn_001", 5.0, relief=0.4)
    realiste.REMPLACE["MurBrique"] = lambda m: realiste._pbr(m, "red_brick_03", 3.0, relief=0.5)
    realiste.REMPLACE["Plateau"] = lambda m: realiste._pbr(m, "metal_plate", 1.2, relief=0.3)
    realiste.REMPLACE["Etabli"] = lambda m: realiste._pbr(m, "brown_planks_05", 1.5, relief=0.3)
    realiste.REMPLACE["TolePorte"] = lambda m: realiste._pbr(m, "painted_metal_shutter", 4.0, relief=0.4)
    realiste.REMPLACE["Rouille"] = lambda m: realiste._pbr(m, "rusty_metal_02", 2.0, relief=0.3)
    realiste.REMPLACE["BetonMur"] = lambda m: realiste._pbr(m, "concrete_wall_008", 4.0, relief=0.3)

# ------------------------------------------------------------------ temps cles
t_but = T("But"); t_pb = T("problem"); t_trap = T("trap"); t_boom = T("Boom")
t_wheels = T("wheels"); t_rod = T("rod"); t_crank = T("crankshaft"); t_shakes = T("shakes")
t_four = T("four"); t_smooth = T("Smooth"); t_light = T("light"); t_squeeze = T("squeeze")
t_five = T("five"); t_spray = T("spray"); t_ignites = T("ignites"); t_breathe = T("breathe")
t_valves = T("valves"); t_cam = T("camshaft"); t_glow = T("glow"); t_water = T("water")
t_turbo = T("turbo"); t_exhaust = T("exhaust"); t_flywheel = T("flywheel"); t_oil = T("oil")
t_paint = T("paint"); t_car = T("drop"); t_bravo = T("Congratulations")

# ------------------------------------------------------------------ materiaux
def principled(m):
    return m.node_tree.nodes["Principled BSDF"]
M = dict(
    sol=mat("SolUsine", (0.5, 0.5, 0.48), 0.8), brique=mat("MurBrique", (0.55, 0.25, 0.18), 0.85),
    beton=mat("BetonMur", (0.6, 0.6, 0.58), 0.85), plateau=mat("Plateau", (0.45, 0.47, 0.5), 0.4, metal=0.8),
    etabli=mat("Etabli", (0.5, 0.32, 0.16), 0.7), tole=mat("TolePorte", (0.3, 0.4, 0.5), 0.5),
    rouille=mat("Rouille", (0.4, 0.25, 0.15), 0.7, metal=0.5),
    jaune=mat("JauneGrue", (0.95, 0.65, 0.05), 0.45), noirm=mat("NoirMat", (0.03, 0.03, 0.03), 0.6),
    rougeo=mat("RougeOutil", (0.75, 0.06, 0.04), 0.35), gris=mat("GrisPoutre", (0.25, 0.27, 0.3), 0.5, metal=0.6),
    fenetre=mat_emission("Fenetre", (0.85, 0.92, 1.0), 2.5), lampe=mat_emission("LampeUsine", (1.0, 0.92, 0.75), 12.0),
    bande=mat("BandeSol", (0.95, 0.75, 0.05), 0.6),
    acier=mat("Acier", (0.62, 0.63, 0.65), 0.28, metal=1.0), acier_f=mat("AcierFonce", (0.2, 0.21, 0.22), 0.35, metal=1.0),
    laiton=mat("Laiton", (0.85, 0.6, 0.22), 0.25, metal=1.0), cuivre=mat("Cuivre", (0.8, 0.45, 0.25), 0.3, metal=1.0),
    durite=mat("Durite", (0.05, 0.05, 0.06), 0.55), radiat=mat("Radiateur", (0.12, 0.12, 0.13), 0.4, metal=0.8),
    peint=mat("PeintureBleue", (0.04, 0.16, 0.45), 0.3, metal=0.2), cache=mat("CacheRouge", (0.7, 0.05, 0.03), 0.3, metal=0.2),
    turbo=mat("TurboFonte", (0.35, 0.33, 0.3), 0.45, metal=0.9),
    flamme=mat_emission("Flamme", (1.0, 0.45, 0.08), 25.0), flamme2=mat_emission("Flamme2", (1.0, 0.75, 0.2), 15.0),
    spray=mat_emission("Spray", (0.85, 0.95, 1.0), 4.0), texte=mat_emission("Texte500", (1.0, 0.45, 0.05), 6.0),
    fantome=mat_emission("Fantome", (0.1, 0.75, 1.0), 4.0), air=mat_emission("AirBleu", (0.3, 0.7, 1.0), 6.0),
)
# acier transparent (cylindres) avec lueur rouge keyable
m_cyl = mat("CylVerre", (0.7, 0.74, 0.8), 0.15, metal=0.4)
principled(m_cyl).inputs["Alpha"].default_value = 0.28
principled(m_cyl).inputs["Emission Color"].default_value = (1.0, 0.18, 0.02, 1)
# bloc : transparent puis peint
m_bloc = mat("BlocMoteur", (0.55, 0.57, 0.6), 0.35, metal=0.7)
principled(m_bloc).inputs["Alpha"].default_value = 0.0
principled(m_bloc).inputs["Emission Color"].default_value = (1.0, 0.18, 0.02, 1)
m_eau = mat("EauRefroid", (0.05, 0.4, 0.95), 0.1)
principled(m_eau).inputs["Alpha"].default_value = 0.45
principled(m_eau).inputs["Emission Color"].default_value = (0.1, 0.5, 1.0, 1)
principled(m_eau).inputs["Emission Strength"].default_value = 1.5
m_airc = mat_emission("AirChaud", (0.5, 0.75, 1.0), 0.0)

if REAL:
    realiste.HDRI = "industrial_workshop_foundry"
ciel_vif(0.8, nuages=False)
sol_l = soleil(2.0, (55, 10, 160))
cam, cvise = camera(32)

# ------------------------------------------------------------------ decor : atelier de moteurs
boite("SolUsine", -16, 16, -12, 10, -0.1, 0.0, M["sol"])
boite("MurFond", -16, 16, 8.0, 8.5, 0, 9, M["brique"])
boite("MurG", -16.5, -16, -12, 8.5, 0, 9, M["brique"])
boite("MurD", 16, 16.5, -12, 8.5, 0, 9, M["beton"])
for x in (-12, -6, 0, 6, 12):                     # grandes fenetres d'atelier
    boite("Fenetre", x - 2.0, x + 2.0, 7.95, 8.0, 3.2, 7.2, M["fenetre"])
    for xx in (x - 1.0, x, x + 1.0):
        boite("Meneau", xx - 0.04, xx + 0.04, 7.9, 7.96, 3.2, 7.2, M["gris"])
    boite("Traverse", x - 2.0, x + 2.0, 7.9, 7.96, 5.16, 5.24, M["gris"])
boite("PorteRoulante", 9.5, 14.5, 7.9, 8.0, 0, 5.0, M["tole"])
for x in (-10, -4.5, 4.5, 10):                    # poteaux metalliques
    for y in (7.4, -9.0):
        boite("Poteau", x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0, 8.5, M["gris"])
for y in (7.0, -8.5):                             # pont roulant jaune
    boite("RailGrue", -15, 15, y - 0.2, y + 0.2, 6.6, 6.9, M["jaune"])
boite("PontGrue", -3.2, -2.6, -8.5, 7.0, 6.9, 7.4, M["jaune"])
boite("Palan", -3.2, -2.6, 1.6, 2.2, 6.3, 6.9, M["jaune"])
courbe("ChaineGrue", [(-2.9, 1.9, 6.3), (-2.9, 1.9, 3.6)], 0.02, M["acier_f"])
cylindre("Crochet", (-2.9, 1.9, 3.5), 0.08, 0.2, M["jaune"], 12)
for x in (-8, -2, 4, 10):                         # lampes suspendues
    for y in (-3.0, 3.5):
        courbe("Suspente", [(x, y, 8.5), (x, y, 5.2)], 0.01, M["noirm"])
        cylindre("Abat", (x, y, 5.1), 0.35, 0.25, M["gris"], 20, r_haut=0.08)
        cylindre("Ampoule", (x, y, 4.96), 0.2, 0.03, M["lampe"], 20)
# etablis, caisses a outils, etageres
for x in (-9.0, -5.5, 3.0, 6.5):
    boite("Etabli", x - 1.5, x + 1.5, 6.4, 7.4, 0.88, 0.95, M["etabli"])
    for dx in (-1.4, 1.4):
        for dy in (6.5, 7.3):
            boite("PiedEtabli", x + dx - 0.04, x + dx + 0.04, dy - 0.04, dy + 0.04, 0, 0.88, M["gris"])
    boite("Etau", x - 1.0, x - 0.7, 6.5, 6.75, 0.95, 1.12, M["acier_f"])
    boite("PanneauOutils", x - 1.4, x + 1.4, 7.75, 7.8, 1.2, 2.4, M["etabli"])
    for k in range(7):
        boite("Outil", x - 1.2 + 0.4 * k, x - 1.15 + 0.4 * k, 7.7, 7.74, 1.5, 1.5 + random.uniform(0.3, 0.7), M["acier"])
for x in (-12.5, 0.2, 12.5):
    boite("Servante", x - 0.45, x + 0.45, 6.6, 7.3, 0.1, 1.05, M["rougeo"])
    for z in (0.35, 0.6, 0.85):
        boite("Tiroir", x - 0.43, x + 0.43, 6.58, 6.6, z, z + 0.02, M["acier"])
for x in (-14.5, 14.5):
    for z in (0.3, 1.3, 2.3):
        boite("Etagere", x - 0.6, x + 0.6, -6, 4, z, z + 0.05, M["gris"])
        for y in range(-5, 4, 2):
            boite("Caisse", x - 0.4, x + 0.4, y, y + 0.9, z + 0.05, z + 0.05 + random.uniform(0.4, 0.8), M["etabli"])
for (x, y) in ((-6.0, 2.5), (5.5, 3.0), (-4.5, -4.5)):           # blocs moteurs bruts sur palettes
    boite("Palette", x - 0.6, x + 0.6, y - 0.5, y + 0.5, 0, 0.14, M["etabli"])
    boite("BlocBrut", x - 0.45, x + 0.45, y - 0.2, y + 0.2, 0.14, 0.6, M["rouille"])
for (x, y) in ((7.5, -2.0), (8.2, -1.2)):                         # futs d'huile
    cylindre("Fut", (x, y, 0.45), 0.3, 0.9, M["rougeo"] if x < 8 else M["tole"], 24)
# marquage au sol autour du banc
for (x0, x1, y0, y1) in ((-2.0, 2.4, -1.4, -1.3), (-2.0, 2.4, 1.3, 1.4), (-2.0, -1.9, -1.4, 1.4), (2.3, 2.4, -1.4, 1.4)):
    boite("BandeSol", x0, x1, y0, y1, 0.0, 0.005, M["bande"])
# eclairage d'atelier
for (x, y, e) in ((0.4, -1.5, 260), (-3.0, 3.0, 400), (4.0, 2.0, 300)):
    la = bpy.data.lights.new("Plafond", "AREA"); la.energy = e; la.size = 2.5; la.color = (1.0, 0.95, 0.88)
    lo = bpy.data.objects.new("Plafond", la); col().objects.link(lo); lo.location = (x, y, 4.2)
fill = bpy.data.lights.new("Fenetres", "AREA"); fill.energy = 900; fill.size = 10; fill.color = (0.85, 0.92, 1.0)
fo = bpy.data.objects.new("Fenetres", fill); col().objects.link(fo); fo.location = (0, 7.5, 5.0); fo.rotation_euler = (R(-70), 0, 0)

# ------------------------------------------------------------------ banc moteur
Z0 = 1.25                     # axe du vilebrequin
boite("Plateau", -0.95, 1.2, -0.42, 0.42, Z0 - 0.31, Z0 - 0.28, M["plateau"])
for x in (-0.9, 1.15):
    for y in (-0.37, 0.37):
        boite("PiedBanc", x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0, Z0 - 0.31, M["jaune"])
boite("Entretoise", -0.9, 1.15, -0.39, -0.35, 0.25, 0.3, M["jaune"])
boite("Entretoise", -0.9, 1.15, 0.35, 0.39, 0.25, 0.3, M["jaune"])

# ------------------------------------------------------------------ le moteur
XS = [-0.45, -0.15, 0.15, 0.45]
FRAC = [0.0, 0.75, 0.25, 0.5]           # ordre d'allumage 1-3-4-2
RV, LB = 0.08, 0.24                     # rayon de manivelle, longueur de bielle
Z_CULASSE = Z0 + 0.44

def z_piston(th):
    return Z0 + RV * math.cos(th) + math.sqrt(LB ** 2 - (RV * math.sin(th)) ** 2)

def construire(nom, final=False):
    """Construit un moteur complet. final=True : version peinte opaque (accroche)."""
    E = {"root": vide(nom, (0, 0, 0))}
    mb = M["peint"] if final else m_bloc
    E["pistons"], E["bielles"], E["manivelles"], E["cyl"], E["flash"], E["spray"], E["injecteurs"], E["lum"] = [], [], [], [], [], [], [], []
    for i, x in enumerate(XS):
        if not final:
            c = cylindre("Cylindre", (x, 0, Z0 + 0.28), 0.11, 0.36, m_cyl, 32, parent=E["root"]); E["cyl"].append(c)
            p = vide("Piston", (x, 0, z_piston(0)), E["root"])
            cylindre("PistonCorps", (0, 0, 0.02), 0.1, 0.12, M["acier"], 32, parent=p)
            for dz in (0.05, 0.065):
                cylindre("Segment", (0, 0, dz), 0.101, 0.006, M["acier_f"], 32, parent=p)
            cylindre("Axe", (0, 0, 0), 0.02, 0.16, M["acier_f"], 12, axe="Y", parent=p)
            E["pistons"].append(p)
            b = vide("Bielle", (x, 0, Z0 + RV), E["root"])
            boite("BielleCorps", -0.012, 0.012, -0.018, 0.018, 0, LB, M["acier"], parent=b)
            cylindre("PiedBielle", (0, 0, 0), 0.035, 0.035, M["acier"], 20, axe="X", parent=b)
            cylindre("TeteBielle", (0, 0, LB), 0.028, 0.03, M["acier"], 20, axe="X", parent=b)
            E["bielles"].append(b)
            mv = vide("Manivelle", (x, 0, Z0), E["root"])
            boite("Bras", -0.055, -0.035, -0.04, 0.04, -0.05, RV + 0.03, M["acier_f"], parent=mv)
            boite("Bras", 0.035, 0.055, -0.04, 0.04, -0.05, RV + 0.03, M["acier_f"], parent=mv)
            cylindre("Maneton", (0, 0, RV), 0.022, 0.09, M["acier"], 16, axe="X", parent=mv)
            boite("Contrepoids", -0.055, 0.055, -0.07, 0.07, -0.1, -0.04, M["acier_f"], parent=mv)
            E["manivelles"].append(mv)
            fl = sphere("Explosion", (x, 0, Z0 + 0.42), 0.095, M["flamme"], 3, parent=E["root"]); fl.scale = (0, 0, 0)
            E["flash"].append(fl)
            ld = bpy.data.lights.new("LumExplo", "POINT"); ld.color = (1.0, 0.5, 0.15); ld.energy = 0; ld.shadow_soft_size = 0.05
            lo = bpy.data.objects.new("LumExplo", ld); col().objects.link(lo); lo.parent = E["root"]; lo.location = (x, -0.2, Z0 + 0.42)
            E["lum"].append(ld)
            sp = cylindre("Spray", (x, 0, Z_CULASSE - 0.05), 0.07, 0.1, M["spray"], 20, r_haut=0.004, parent=E["root"]); sp.scale = (0, 0, 0)
            E["spray"].append(sp)
        inj = cylindre("Injecteur", (x, 0, Z0 + 0.52), 0.015, 0.16, M["laiton"], 12, parent=E["root"]); E["injecteurs"].append(inj)
    if not final:
        E["arbre"] = cylindre("Tourillon", (0, 0, Z0), 0.03, 1.3, M["acier"], 16, axe="X", parent=E["root"])
    # bloc, culasse, soupapes, arbres a cames
    E["bloc"] = boite("Bloc", -0.62, 0.62, -0.17, 0.17, Z0 + 0.06, Z0 + 0.46, mb, parent=E["root"])
    for y, sgn in ((-0.17, -1), (0.17, 1)):
        for x in (-0.5, -0.3, -0.1, 0.1, 0.3, 0.5):
            boite("Nervure", x - 0.012, x + 0.012, min(y, y + sgn * 0.02), max(y, y + sgn * 0.02), Z0 + 0.08, Z0 + 0.44, mb, parent=E["root"]) if final else None
    E["culasse"] = boite("Culasse", -0.62, 0.62, -0.17, 0.17, Z0 + 0.46, Z0 + 0.6, mb, parent=E["root"])
    E["soupapes"], E["cames"] = [], []
    if not final:
        for i, x in enumerate(XS):
            for y in (-0.05, 0.05):
                v = vide("Soupape", (x, y, 0), E["root"])
                cylindre("Tige", (0, 0, Z0 + 0.565), 0.008, 0.24, M["acier"], 8, parent=v)
                cylindre("Tete", (0, 0, Z_CULASSE + 0.006), 0.04, 0.012, M["acier"], 20, parent=v)
                cylindre("Ressort", (0, 0, Z0 + 0.64), 0.02, 0.06, M["cuivre"], 10, parent=v)
                E["soupapes"].append(v)
                cm = vide("Came", (x, y, Z0 + 0.72), E["root"])
                cylindre("CameDisque", (0, 0, 0), 0.026, 0.03, M["acier_f"], 20, axe="X", parent=cm)
                sphere("CameNez", (0, 0, 0.022), 0.017, M["acier_f"], 2, parent=cm).scale = (1.0, 1.0, 1.3)
                E["cames"].append(cm)
        E["arbres_cames"] = [cylindre("ArbreCames", (0, y, Z0 + 0.72), 0.012, 1.3, M["acier"], 12, axe="X", parent=E["root"]) for y in (-0.05, 0.05)]
    # refroidissement
    E["chemises"] = []
    if not final:
        for x in XS:
            E["chemises"].append(cylindre("Chemise", (x, 0, Z0 + 0.28), 0.135, 0.3, m_eau, 32, parent=E["root"]))
    E["radiateur"] = vide("Radiateur", (1.02, 0, Z0 + 0.22), E["root"])
    boite("RadCadre", -0.03, 0.03, -0.32, 0.32, -0.4, 0.4, M["radiat"], parent=E["radiateur"])
    for k in range(14):
        boite("Ailette", -0.035, 0.035, -0.3 + 0.045 * k, -0.295 + 0.045 * k, -0.38, 0.38, M["acier"], parent=E["radiateur"])
    E["ventilo"] = vide("Ventilateur", (0.92, 0, Z0 + 0.22), E["root"])
    cylindre("Moyeu", (0, 0, 0), 0.04, 0.05, M["noirm"], 16, axe="X", parent=E["ventilo"])
    for k in range(6):
        pl = boite("Pale", -0.01, 0.01, -0.035, 0.035, 0.03, 0.27, M["noirm"], parent=E["ventilo"])
        pl.rotation_euler = (R(60 * k), R(18), 0)
    E["durites"] = [courbe("Durite", [(0.62, 0.0, Z0 + 0.52), (0.8, 0.0, Z0 + 0.56), (0.99, 0.0, Z0 + 0.52)], 0.025, M["durite"], parent=E["root"]),
                    courbe("Durite", [(0.62, 0.08, Z0 + 0.1), (0.8, 0.12, Z0 - 0.05), (0.99, 0.1, Z0 - 0.12)], 0.025, M["durite"], parent=E["root"])]
    # turbo + collecteur
    E["turbo"] = vide("Turbo", (0.3, -0.42, Z0 + 0.5), E["root"])
    sphere("Escargot", (0, 0, 0), 0.11, M["turbo"], 3, parent=E["turbo"]).scale = (1.0, 0.55, 1.0)
    cylindre("Entree", (0, -0.1, 0), 0.07, 0.12, M["turbo"], 24, axe="Y", parent=E["turbo"])
    E["turbine"] = vide("Turbine", (0, -0.165, 0), E["turbo"])
    for k in range(9):
        pl = boite("Aube", -0.005, 0.005, -0.004, 0.004, 0.01, 0.06, M["acier"], parent=E["turbine"])
        pl.rotation_euler = (0, R(40 * k), R(25)); pl.rotation_mode = "YXZ"
    cylindre("Sortie", (0.12, 0, 0.12), 0.045, 0.22, M["turbo"], 20, parent=E["turbo"])
    E["collecteur"] = []
    for x in XS:
        E["collecteur"].append(courbe("Collecteur", [(x, -0.17, Z0 + 0.53), (x, -0.27, Z0 + 0.53), (min(x * 0.6 + 0.12, 0.3), -0.36, Z0 + 0.51), (0.3, -0.4, Z0 + 0.5)],
                                      0.025, M["acier_f"], parent=E["root"]))
    # volant moteur, carter d'huile, peinture
    E["volant"] = vide("Volant", (-0.72, 0, Z0), E["root"])
    cylindre("VolantDisque", (0, 0, 0), 0.26, 0.05, M["acier"], 48, axe="X", parent=E["volant"])
    cylindre("Couronne", (0, 0, 0), 0.275, 0.035, M["acier_f"], 64, axe="X", parent=E["volant"])
    for k in range(6):
        a = R(60 * k)
        cylindre("Trou", (-0.027, 0.16 * math.cos(a), 0.16 * math.sin(a)), 0.03, 0.004, M["noirm"], 16, axe="X", parent=E["volant"])
    E["carter"] = boite("CarterHuile", -0.6, 0.6, -0.15, 0.15, Z0 - 0.22, Z0 - 0.09, M["acier_f"], parent=E["root"])
    E["bas_bloc"] = boite("BasBloc", -0.62, 0.62, -0.17, 0.17, Z0 - 0.09, Z0 + 0.06, M["peint"], parent=E["root"])
    E["cache"] = boite("CacheCulbuteurs", -0.6, 0.6, -0.14, 0.14, Z0 + 0.6, Z0 + 0.78, M["cache"], parent=E["root"])
    E["bouchon"] = cylindre("Bouchon", (0.3, 0, Z0 + 0.8), 0.035, 0.04, M["laiton"], 16, parent=E["root"])
    for x in (-0.4, 0.4):
        for y in (-0.15, 0.15):
            boite("SupportMoteur", x - 0.04, x + 0.04, y - 0.03, y + 0.03, Z0 - 0.28, Z0 - 0.09, M["noirm"], parent=E["root"])
    return E

E = construire("Moteur")
EF = construire("MoteurFinal", final=True)

# ------------------------------------------------------------------ la voiture (moteur transversal, capot ouvert)
MC = dict(caisse=mat("CarrosserieAuto", (0.62, 0.03, 0.03), 0.18, metal=0.5), vitre=mat("VitreAuto", (0.03, 0.04, 0.05), 0.05, alpha=0.55),
          noir=mat("PlastiqueNoir", (0.02, 0.02, 0.02), 0.5), pneu=mat("Pneu", (0.03, 0.03, 0.03), 0.8),
          jante=mat("Jante", (0.75, 0.76, 0.78), 0.2, metal=1.0), phare=mat_emission("PhareAuto", (1.0, 0.97, 0.9), 6.0),
          feu=mat_emission("FeuArriere", (1.0, 0.05, 0.02), 4.0), baie=mat("BaieMoteur", (0.08, 0.08, 0.09), 0.5, metal=0.4))
CAR = vide("Voiture", (3.7, 1.3, 0)); CAR.rotation_euler = (0, 0, R(35))
def arrondi(ob, l=0.04, seg=3):
    b = ob.modifiers.new("arrondi", "BEVEL"); b.width = l; b.segments = seg; b.limit_method = "ANGLE"
    b.harden_normals = True; lisse(ob)
    return ob
def tore(nom, Rg, r, m, parent=None, n=40, k=12):
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); rows = []
    for i in range(n):
        a = TAU * i / n; row = []
        for j in range(k):
            b = TAU * j / k; rr = Rg + r * math.cos(b); h = r * math.sin(b)
            row.append(bm.verts.new((rr * math.cos(a), h, rr * math.sin(a))))
        rows.append(row)
    for i in range(n):
        for j in range(k):
            bm.faces.new([rows[i][j], rows[(i + 1) % n][j], rows[(i + 1) % n][(j + 1) % k], rows[i][(j + 1) % k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return lisse(nouveau(nom, me, m, parent))
def car_prisme(nom, poly, y0, y1, m, l=0.03):
    o = prisme(nom, poly, y0, y1, m, parent=CAR)
    if l:
        arrondi(o, l)
    return o
car_prisme("CaisseArriere", [(-0.75, 0.3), (-0.75, 0.86), (1.9, 0.9), (2.05, 0.8), (2.05, 0.38), (1.75, 0.3)], -0.89, 0.89, MC["caisse"])
for (a, b) in ((0.69, 0.89), (-0.89, -0.69)):
    car_prisme("Aile", [(-2.05, 0.35), (-2.08, 0.55), (-2.0, 0.78), (-0.75, 0.86), (-0.75, 0.3)], a, b, MC["caisse"])
car_prisme("Nez", [(-2.05, 0.35), (-2.08, 0.55), (-2.0, 0.78), (-1.85, 0.8), (-1.85, 0.3)], -0.69, 0.69, MC["caisse"])
boite("FondBaie", -1.85, -0.75, -0.69, 0.69, 0.22, 0.27, MC["baie"], parent=CAR)
boite("Tablier", -0.8, -0.75, -0.69, 0.69, 0.27, 0.86, MC["baie"], parent=CAR)
car_prisme("Habitacle", [(-0.75, 0.86), (0.15, 1.38), (1.45, 1.42), (1.95, 0.92), (1.95, 0.88)], -0.8, 0.8, MC["vitre"], 0.02)
car_prisme("Toit", [(0.12, 1.37), (1.47, 1.41), (1.47, 1.46), (0.18, 1.43)], -0.82, 0.82, MC["caisse"], 0.01)
for y in (-0.8, 0.8):
    for (x0, z0, x1, z1) in ((-0.75, 0.86, 0.15, 1.38), (1.45, 1.42, 1.95, 0.92)):
        courbe("Montant", [(x0, y, z0), (x1, y, z1)], 0.035, MC["caisse"], parent=CAR)
capot = vide("Capot", (-0.75, 0, 0.87), CAR); capot.rotation_euler = (0, R(62), 0)
o = boite("CapotTole", -1.27, 0, -0.86, 0.86, -0.015, 0.015, MC["caisse"], parent=capot); arrondi(o, 0.01)
courbe("Bequille", [(-1.7, 0.6, 0.8), (-1.25, 0.6, 1.95)], 0.008, MC["jante"], parent=CAR)
for x in (-1.35, 1.35):
    for y in (-0.8, 0.8):
        w = vide("Roue", (x, y, 0.33), CAR)
        tore("Pneu", 0.24, 0.09, MC["pneu"], parent=w)
        cylindre("JanteAuto", (0, 0, 0), 0.22, 0.12, MC["jante"], 32, axe="Y", parent=w)
for y in (-0.6, 0.6):
    boite("PhareAuto", -2.09, -2.0, y - 0.17, y + 0.17, 0.62, 0.72, MC["phare"], parent=CAR)
    boite("FeuArriere", 2.03, 2.08, y - 0.15, y + 0.15, 0.68, 0.78, MC["feu"], parent=CAR)
boite("Calandre", -2.1, -2.03, -0.38, 0.38, 0.42, 0.6, MC["noir"], parent=CAR)
boite("Retro", -0.55, -0.4, -1.02, -0.89, 0.98, 1.08, MC["caisse"], parent=CAR); boite("Retro", -0.55, -0.4, 0.89, 1.02, 0.98, 1.08, MC["caisse"], parent=CAR)
EF["root"].parent = CAR; EF["root"].location = (-1.3, 0, -0.12); EF["root"].rotation_euler = (0, 0, R(90))
EF["root"].scale = (0.5, 0.5, 0.5)
EF_BASE = Vector(EF["root"].location)
bpy.context.view_layer.update()
BAIE = CAR.matrix_world @ Vector((-1.3, 0, 0.62))

# ------------------------------------------------------------------ ouvriers
import humain as HU
ouvriers = []
for k, (x, y) in enumerate(((-3.3, 3.2), (2.1, 2.9), (-4.2, 0.8))):
    h = HU.charger(f"Ouvrier{k}")
    h.racine.location = (x, y, 0); h.racine.rotation_euler = (0, 0, math.atan2(-y, -x))
    h.poser(HU.POSES["debout"]); h.cle(1)
    ouvriers.append(h)

# ------------------------------------------------------------------ outils
def apparait(ob, t, d=0.35):
    pop(ob, t, d, echelle=tuple(ob.scale))
def disparait(ob, t, d=0.25):
    e = tuple(ob.scale)
    cle(ob, "scale", t - 0.001, e); cle(ob, "scale", t + d, (0, 0, 0))
def constant(ob, path):
    for fc in _fcurves(ob):
        if fc.data_path == path:
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
def lisse01(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
def cle_input(inp, t, v):
    inp.default_value = v; inp.keyframe_insert("default_value", frame=f(t))

# ------------------------------------------------------------------ accroche : moteur fini, puis hologramme
def vis2(ob, intervalles):
    for o in [ob] + list(ob.children_recursive):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        for (a, b) in intervalles:
            o.hide_render = False; o.keyframe_insert("hide_render", frame=max(1, f(a)))
            if b is not None:
                o.hide_render = True; o.keyframe_insert("hide_render", frame=f(b))
        for fc in _fcurves(o):
            if fc.data_path == "hide_render":
                for k in fc.keyframe_points:
                    k.interpolation = "CONSTANT"
vis2(EF["root"], [(0, t_but), (t_car - 0.1, None)])
vis2(E["root"], [(0, t_car + 0.3)])
vis2(E["bloc"], [(t_four - 0.2, t_car + 0.3)]); vis2(E["culasse"], [(t_breathe - 0.05, t_car + 0.3)])
bpy.context.view_layer.update()
INV_EF = EF["root"].matrix_world.inverted()
fant_root = vide("FantomeRacine", (0, 0, 0))
for o in EF["root"].children_recursive:
    if o.type not in ("MESH", "CURVE"):
        continue
    me = o.to_mesh().copy() if o.type == "CURVE" else o.data.copy()
    if o.type == "CURVE":
        o.to_mesh_clear()
    g = bpy.data.objects.new("Fantome", me); col().objects.link(g)
    g.data.materials.clear(); g.data.materials.append(M["fantome"])
    g.matrix_world = INV_EF @ o.matrix_world
    g.parent = fant_root; g.matrix_parent_inverse = fant_root.matrix_world.inverted()
    w = g.modifiers.new("fil", "WIREFRAME"); w.thickness = 0.006
cle(fant_root, "rotation_euler", t_but, (0, 0, R(-20)))
cle(fant_root, "rotation_euler", t_pb, (0, 0, R(25)))
visible(fant_root, t_but, t_pb + 0.1)
cle(fant_root, "scale", t_pb - 0.35, (1, 1, 1)); cle(fant_root, "scale", t_pb + 0.05, (0, 0, 0), "BACK", "EASE_IN")

# ------------------------------------------------------------------ 1. le feu
X1 = XS[0]
feu = vide("Feu", (X1, 0, Z0 - 0.28))
cylindre("Brasero", (0, 0, 0.04), 0.12, 0.08, M["acier_f"], 24, r_haut=0.15, parent=feu)
flammes = []
for k in range(5):
    a = TAU * k / 5
    fl = cylindre("FlammeFeu", (0.05 * math.cos(a), 0.05 * math.sin(a), 0.16), 0.045, 0.18, M["flamme2" if k % 2 else "flamme"], 12, r_haut=0.0, parent=feu)
    flammes.append(fl)
lf = bpy.data.lights.new("LumFeu", "POINT"); lf.color = (1.0, 0.55, 0.2); lf.energy = 0
lfo = bpy.data.objects.new("LumFeu", lf); col().objects.link(lfo); lfo.location = (X1, -0.25, Z0 - 0.05)
apparait(feu, t_pb, 0.4)
disparait(feu, t_trap + 0.3, 0.3)
lf.keyframe_insert("energy", frame=f(t_pb)); lf.energy = 60; lf.keyframe_insert("energy", frame=f(t_pb + 0.3))
lf.keyframe_insert("energy", frame=f(t_trap + 0.3)); lf.energy = 0; lf.keyframe_insert("energy", frame=f(t_trap + 0.6))

# ------------------------------------------------------------------ apparitions du moteur
apparait(E["cyl"][0], t_trap + 0.5); apparait(E["pistons"][0], t_trap + 1.4)
apparait(E["bielles"][0], t_rod); apparait(E["manivelles"][0], t_crank); apparait(E["arbre"], t_crank + 0.1)
for i in (2, 3, 1):
    k = (2, 3, 1).index(i)
    tt = t_four - 0.1 + 0.18 * k
    for lst in ("cyl", "pistons", "bielles", "manivelles"):
        apparait(E[lst][i], tt)
for ob in E["injecteurs"]:
    apparait(ob, t_spray - 0.4)
for ob in (E["culasse"],):
    apparait(ob, t_breathe)
for k, ob in enumerate(E["soupapes"]):
    apparait(ob, t_valves + 0.04 * k, 0.3)
for k, ob in enumerate(E["cames"] + E["arbres_cames"]):
    apparait(ob, t_cam + 0.02 * k, 0.3)
for k, ob in enumerate(E["chemises"]):
    apparait(ob, t_water + 0.1 * k)
apparait(E["radiateur"], t_water + 0.5); apparait(E["ventilo"], t_water + 0.6)
for ob in E["durites"]:
    apparait(ob, t_water + 0.7)
apparait(E["turbo"], t_turbo - 0.1)
for k, ob in enumerate(E["collecteur"]):
    apparait(ob, t_exhaust - 0.2 + 0.08 * k)
apparait(E["volant"], t_flywheel)
apparait(E["carter"], t_oil); apparait(E["bas_bloc"], t_oil + 0.1)
apparait(E["cache"], t_paint + 0.2); apparait(E["bouchon"], t_paint + 0.3)
for ob in E["root"].children:
    if ob.name.startswith("SupportMoteur"):
        apparait(ob, t_oil)
for ob in E["chemises"]:
    disparait(ob, t_paint + 0.5)
# bloc : apparait transparent avec les 4 cylindres, puis peint
pb = principled(m_bloc)
pb.inputs["Alpha"].default_value = 0.0
cle_input(pb.inputs["Alpha"], 0, 0.0); cle_input(pb.inputs["Alpha"], t_four + 0.4, 0.0); cle_input(pb.inputs["Alpha"], t_four + 0.9, 0.12)
cle_input(pb.inputs["Alpha"], t_paint - 0.1, 0.12); cle_input(pb.inputs["Alpha"], t_paint + 0.4, 1.0)
cle_input(pb.inputs["Base Color"], t_paint - 0.1, (0.55, 0.57, 0.6, 1)); cle_input(pb.inputs["Base Color"], t_paint + 0.4, (0.04, 0.16, 0.45, 1))
cle_input(pb.inputs["Metallic"], t_paint - 0.1, 0.7); cle_input(pb.inputs["Metallic"], t_paint + 0.4, 0.2)
visible(E["bloc"], t_four - 0.2)
visible(E["culasse"], t_breathe - 0.05)
# chauffe au rouge puis refroidissement
for m_ in (m_cyl, m_bloc):
    es = principled(m_).inputs["Emission Strength"]
    cle_input(es, 0, 0.0); cle_input(es, t_glow - 0.2, 0.0); cle_input(es, t_glow + 0.8, 3.0 if m_ is m_cyl else 1.5)
    cle_input(es, t_water + 0.4, 3.0 if m_ is m_cyl else 1.5); cle_input(es, t_water + 1.6, 0.0)
cylA = principled(m_cyl).inputs["Alpha"]
cle_input(cylA, t_glow - 0.2, 0.28); cle_input(cylA, t_glow + 0.5, 0.6); cle_input(cylA, t_water + 1.6, 0.28)

# texte 500 degres
cu = bpy.data.curves.new("T500", "FONT"); cu.body = "500°C"; cu.size = 0.11; cu.extrude = 0.008; cu.align_x = "CENTER"
txt = bpy.data.objects.new("Texte500", cu); col().objects.link(txt); cu.materials.append(M["texte"])
txt.location = (X1 + 0.02, -0.16, Z0 + 0.66); txt.rotation_euler = (R(90), 0, R(20))
pop(txt, t_five, 0.35, t_fin=t_breathe - 0.3)

# fleches d'air (turbo)
fl_air = []
for k in range(5):
    a = fleche("FlecheAir", M["air"], 0.16, 0.012)
    orienter(a, (0, 1, 0)); fl_air.append(a)
for k, a in enumerate(fl_air):
    for c in range(6):
        t0 = t_turbo + 0.15 * k + 0.75 * c
        if t0 > t_flywheel:
            break
        cle(a, "location", t0, (0.3 + random.uniform(-0.04, 0.04), -0.95, Z0 + 0.5 + random.uniform(-0.04, 0.04)))
        cle(a, "location", t0 + 0.7, (0.3, -0.62, Z0 + 0.5))
        for fc in _fcurves(a):
            for kk in fc.keyframe_points:
                kk.interpolation = "LINEAR"
    cle(a, "scale", 0, (0, 0, 0)); cle(a, "scale", t_turbo, (0, 0, 0)); cle(a, "scale", t_turbo + 0.2, (1, 1, 1))
    cle(a, "scale", t_flywheel, (1, 1, 1)); cle(a, "scale", t_flywheel + 0.2, (0, 0, 0))

# ------------------------------------------------------------------ cinematique (angle du vilebrequin)
t_lent0, t_lent1 = t_light - 0.2, t_ignites + 0.05
OM_A, OM_B = TAU * 1.1, TAU * 1.3
def construire_theta():
    th = []; v = 0.0; dt = 1.0 / FPS
    n = f(DUREE)
    for fr in range(1, n + 1):
        t = (fr - 1) / FPS
        th.append(v)
        if t < t_boom:
            om = 0.0
        elif t < t_lent0:
            om = OM_A
        elif t < t_lent1:
            om = None
        else:
            om = OM_A + (OM_B - OM_A) * lisse01((t - t_lent1) / 3.0)
        if om is not None:
            v += om * dt
    return th
TH = construire_theta()
# fenetre lente : piston 1 a mi-course -> point bas a 'squeeze' -> point haut pile a 'ignites'
fa, fs, fi = f(t_lent0), f(t_squeeze), f(t_lent1)
th_a = TH[fa - 1]
th_bas = TAU * math.ceil((th_a + 0.5 * math.pi - math.pi) / TAU) + math.pi
th_haut = th_bas + math.pi
for fr in range(fa, fi + 1):
    if fr <= fs:
        u = (fr - fa) / max(1, fs - fa); TH[fr - 1] = th_a + (th_bas - th_a) * u
    else:
        u = (fr - fs) / max(1, fi - fs); TH[fr - 1] = th_bas + (th_haut - th_bas) * u
decal = th_haut - TH[fi - 1]
dt = 1.0 / FPS
for fr in range(fi + 1, len(TH) + 1):
    t = (fr - 1) / FPS
    TH[fr - 1] = TH[fr - 2] + (OM_A + (OM_B - OM_A) * lisse01((t - t_lent1) / 3.0)) * dt

def angle_i(th, i):
    return th - TAU * FRAC[i]

air = cylindre("AirComprime", (X1, 0, Z0 + 0.4), 0.098, 1.0, m_airc, 32, parent=E["root"]); air.scale = (0, 0, 0)
ec, es_air = m_airc.node_tree.nodes["Emission"].inputs[0], m_airc.node_tree.nodes["Emission"].inputs[1]
phase_feu = (t_trap + 1.4, t_boom)       # petit feu enferme au dessus du piston

for fr in range(1, f(DUREE) + 1):
    t = (fr - 1) / FPS
    th = TH[fr - 1]
    lent = t_lent0 <= t < t_lent1
    # vibrations : un seul cylindre secoue le moteur
    sec = 0.012 * math.sin(th) if (t_crank <= t < t_smooth) else 0.0
    E["root"].location = (0, sec, 0.4 * sec); E["root"].keyframe_insert("location", frame=fr)
    for i in range(4):
        a = angle_i(th, i)
        zp = z_piston(a)
        E["pistons"][i].location.z = zp; E["pistons"][i].keyframe_insert("location", index=2, frame=fr)
        b = E["bielles"][i]
        b.location = (XS[i], RV * math.sin(a), Z0 + RV * math.cos(a))
        b.rotation_euler = (math.asin(RV * math.sin(a) / LB), 0, 0)
        b.keyframe_insert("location", frame=fr); b.keyframe_insert("rotation_euler", frame=fr)
        mv = E["manivelles"][i]; mv.rotation_euler = (-a, 0, 0); mv.keyframe_insert("rotation_euler", frame=fr)
        # explosion juste apres le point haut
        am = a % TAU
        fl = E["flash"][i]; force = 0.0
        if t >= t_boom and not lent and am < 1.2:
            force = 1.0 - am / 1.2
        if i == 0 and t < t_boom and phase_feu[0] <= t:
            force = 0.35 + 0.08 * math.sin(t * 40)
        if i > 0 and t < t_four + 0.4:
            force = 0.0
        if t_lent0 <= t < t_lent1 + 0.02:
            force = 0.0
        if i == 0 and t_lent1 - 0.02 <= t < t_lent1 + 0.7:
            force = max(force, 1.3 * (1.0 - (t - t_lent1) / 0.7))
        if i == 0 and t_boom <= t < t_boom + 0.5:
            force = max(force, 1.4 * (1.0 - (t - t_boom) / 0.5))
        fl.location = (XS[i], 0, max(zp + 0.09, Z0 + 0.4)); fl.scale = (force, force, 0.35 * force + 0.001 * (force > 0))
        fl.keyframe_insert("location", frame=fr); fl.keyframe_insert("scale", frame=fr)
        E["lum"][i].energy = 25 * force; E["lum"][i].keyframe_insert("energy", frame=fr)
        # injection
        sp = E["spray"][i]; sv = 0.0
        if t >= t_spray - 0.1 and not lent and (am > TAU - 0.45):
            sv = 1.0
        if i == 0 and t_spray - 0.1 <= t < t_lent1:
            sv = 0.6 + 0.4 * lisse01((t - t_spray + 0.1) / 0.4)
        if t < t_spray - 0.1:
            sv = 0.0
        sp.scale = (sv, sv, sv); sp.keyframe_insert("scale", frame=fr)
        # soupapes (cycle a 4 temps : arbre a cames a demi-vitesse)
        for j in range(2):
            v = E["soupapes"][2 * i + j]
            phi = a / 2 + (0.0 if j == 0 else math.pi / 2)
            lift = 0.03 * max(0.0, -math.cos(phi)) ** 4
            v.location.z = -lift; v.keyframe_insert("location", index=2, frame=fr)
            cm = E["cames"][2 * i + j]; cm.rotation_euler = (-phi, 0, 0); cm.keyframe_insert("rotation_euler", frame=fr)
    # air comprime dans le cylindre 1 (bleu -> orange)
    if t_squeeze - 0.2 <= t < t_lent1 + 0.1:
        a = angle_i(th, 0); zp = z_piston(a); top = zp + 0.08
        air.location = (X1, 0, (top + Z_CULASSE) / 2); air.scale = (1, 1, max(0.002, Z_CULASSE - top))
        u = lisse01((t - t_squeeze) / max(0.1, t_lent1 - t_squeeze))
        ec.default_value = (0.3 + 0.7 * u, 0.7 - 0.45 * u, 1.0 - 0.95 * u, 1); es_air.default_value = 2.0 + 10.0 * u ** 2
    else:
        air.scale = (0, 0, 0)
    air.keyframe_insert("location", frame=fr); air.keyframe_insert("scale", frame=fr)
    ec.keyframe_insert("default_value", frame=fr); es_air.keyframe_insert("default_value", frame=fr)
    # volant, ventilateur, turbine
    E["volant"].rotation_euler = (-th, 0, 0); E["volant"].keyframe_insert("rotation_euler", frame=fr)
    E["ventilo"].rotation_euler = (-1.3 * th, 0, 0); E["ventilo"].keyframe_insert("rotation_euler", frame=fr)
    E["turbine"].rotation_euler = (0, 6 * th, 0); E["turbine"].keyframe_insert("rotation_euler", frame=fr)
    # flammes du feu
    if t < t_trap + 0.7:
        for k, fl_ in enumerate(flammes):
            s_ = 0.8 + 0.35 * math.sin(t * 17 + k * 2.1) * math.sin(t * 7.3 + k)
            fl_.scale = (1, 1, s_); fl_.keyframe_insert("scale", frame=fr)
    # moteur final (accroche) : tourne et vibre
    if t <= t_but + 0.1 or t >= t_car - 0.2:
        EF["volant"].rotation_euler = (-t * TAU * 2.5, 0, 0); EF["volant"].keyframe_insert("rotation_euler", frame=fr)
        EF["ventilo"].rotation_euler = (-t * TAU * 3.0, 0, 0); EF["ventilo"].keyframe_insert("rotation_euler", frame=fr)
        EF["turbine"].rotation_euler = (0, t * TAU * 12, 0); EF["turbine"].keyframe_insert("rotation_euler", frame=fr)
        EF["root"].location = EF_BASE + Vector((0.002 * math.sin(t * 90), 0, 0.0015 * math.sin(t * 77))); EF["root"].keyframe_insert("location", frame=fr)

# ouvriers : admirent a la fin et pendant l'accroche
for h in ouvriers:
    for t, pose in ((0, HU.POSES["admire"]), (t_but, HU.POSES["debout"]), (t_car - 0.1, HU.POSES["debout"]), (t_car + 0.5, HU.POSES["admire"])):
        h.poser(pose); h.cle(f(t))

# ------------------------------------------------------------------ camera
C = Vector((0.1, 0, Z0 + 0.2))
def cam_at(t):
    if t < t_but:
        a = R(-160) + 0.1 * t
        return BAIE + Vector((3.0 * math.cos(a), 3.0 * math.sin(a), 1.9)), BAIE + Vector((0.1, 0.1, 0)), 30
    if t < t_pb:
        return Vector((1.9, -2.6, Z0 + 0.8)), C + Vector((0, 0, 0.1)), 30
    c1 = Vector((X1, 0, 0))
    if t < t_trap + 0.3:
        return c1 + Vector((0.45, -1.5, Z0 + 0.15)), c1 + Vector((0, 0, Z0 - 0.15)), 35
    if t < t_rod - 0.2:
        u = (t - t_trap) / (t_rod - t_trap)
        return c1 + Vector((0.45 - 0.1 * u, -1.3 + 0.1 * u, Z0 + 0.42)), c1 + Vector((0, 0, Z0 + 0.27)), 35
    if t < t_four - 0.3:
        return c1 + Vector((0.6, -1.3, Z0 + 0.35)), c1 + Vector((0, 0, Z0 + 0.2)), 34
    if t < t_light - 0.2:
        u = (t - t_four) / (t_light - t_four)
        return Vector((1.1 - 0.3 * u, -2.3 + 0.2 * u, Z0 + 0.75)), Vector((0.0, 0, Z0 + 0.2)), 30
    if t < t_breathe - 0.2:
        u = (t - t_light) / (t_breathe - t_light)
        return c1 + Vector((0.42 - 0.05 * u, -1.0 + 0.1 * u, Z0 + 0.55)), c1 + Vector((-0.03, 0, Z0 + 0.36)), 35
    if t < t_glow - 0.2:
        return Vector((0.7, -1.55, Z0 + 1.15)), Vector((0.0, 0, Z0 + 0.52)), 32
    if t < t_turbo - 0.2:
        u = (t - t_glow) / (t_turbo - t_glow)
        return Vector((1.9 + 0.2 * u, -1.9, Z0 + 0.6)), Vector((0.25, 0, Z0 + 0.2)), 30
    if t < t_flywheel - 0.2:
        return Vector((1.25, -1.55, Z0 + 0.85)), Vector((0.45, -0.3, Z0 + 0.45)), 32
    if t < t_car - 0.2:
        u = (t - t_flywheel) / (t_car - t_flywheel)
        return Vector((-1.9 + 0.3 * u, -1.9, Z0 + 0.6)), Vector((-0.1, 0, Z0 + 0.15)), 30
    u = (t - t_car + 0.2) / (DUREE - t_car + 0.2)
    a = R(-135) + R(25) * lisse01(u)
    r = 2.7 + 1.6 * u
    return BAIE + Vector((r * math.cos(a), r * math.sin(a), 1.8 - 0.4 * u)), BAIE + Vector((0.3 * u, 0.4 * u, 0.1 * u)), 28

rendu(s, samples=12)
for fr in range(1, f(DUREE) + 1):
    t = (fr - 1) / FPS
    p, v, lens = cam_at(t)
    cam.location = p; cam.keyframe_insert("location", frame=fr)
    cvise.location = v; cvise.keyframe_insert("location", frame=fr)
    cam.data.lens = lens * 0.78; cam.data.keyframe_insert("lens", frame=fr)
for ob in (cam, cvise):
    constant(ob, "location")
s.render.use_motion_blur = False
lancer(s, os.path.join(ICI, "frames"))

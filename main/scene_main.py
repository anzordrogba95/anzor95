"""Video 'How do you build a human hand' (88 s) - main droite a l'echelle reelle dans un laboratoire de bio-ingenierie.
python scene_main.py [--test 1,5,9] [--range 1:2121] [--out DOSSIER]"""
import sys, math, random, json, os
sys.path.insert(0, "/home/user/outils")
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import bpy, bmesh, mathutils
from mathutils import Vector, Matrix, Quaternion
from commun import *
from commun import _fcurves
R = math.radians
TAU = 2 * math.pi

MOTS = json.load(open(os.path.join(ICI, "mots.json")))
def T(mot, n=1):
    k = 0
    for w in MOTS:
        if w["mot"].lower().strip(".,!?…:").startswith(mot.lower()):
            k += 1
            if k == n:
                return w["debut"]
    raise KeyError(mot)

DUREE = 88.3
s = init(DUREE, graine=31)
REAL = os.environ.get("REALISTE") == "1"
if REAL:
    import realiste
    realiste.HDRI = "studio_small_09"
import main3d as H
P = H.P

# ------------------------------------------------------------------ temps
t_crush = T("crush"); t_but = T("But"); t_pb = T("First"); t_bend = T("bend"); t_bones = T("bones", 2)
t_eight = T("Eight"); t_pebbles = T("pebbles"); t_five = T("Five"); t_fourteen = T("fourteen"); t_three = T("three")
t_two = T("two"); t_grind = T("grinding"); t_wear = T("wear"); t_cap = T("cap"); t_cart = T("cartilage")
t_bathed = T("bathed"); t_tie = T("tie"); t_lig = T("ligaments"); t_move = T("move"); t_muscles = T("Muscles")
t_put = T("Put"); t_fat = T("fat"); t_keep = T("keep"); t_forearm = T("forearm"); t_pull = T("pull")
t_tendons = T("tendons"); t_strings = T("strings"); t_pulled = T("pulled"); t_snap = T("snap"); t_bow = T("bowstring")
t_strap = T("strap"); t_pulleys = T("pulleys"); t_secret = T("secret"); t_thumb = T("thumb", 2); t_swing = T("swing")
t_touch = T("touch"); t_grip = T("grip"); t_fuel = T("fuel"); t_arteries = T("arteries"); t_join = T("join")
t_arches = T("arches"); t_feeding = T("feeding"); t_feel = T("feel"); t_nerves = T("nerves"); t_branch = T("branch")
t_sensors = T("sensors"); t_tip = T("fingertip"); t_hair = T("hair"); t_protect = T("protect"); t_pads = T("pads")
t_skin = T("skin"); t_thick = T("thick"); t_thin = T("thin"); t_back = T("back"); t_print = T("Fingerprint")
t_nail = T("nail"); t_push = T("push"); t_plug = T("Plug"); t_brain = T("brain"); t_squeeze = T("squeeze")
t_bravo = T("Congratulations")

# ------------------------------------------------------------------ materiaux
M = dict(
    os=H.mat_os(), cart=mat("Cartilage", (0.78, 0.82, 0.86), 0.12), synovie=mat("Synovie", (0.75, 0.88, 1.0), 0.03, alpha=0.22),
    ligament=mat("Ligament", (0.93, 0.9, 0.84), 0.3, bruit=0.1, echelle=400.0),
    muscle=H.mat_fibres("Muscle", (0.5, 0.06, 0.05), (0.28, 0.02, 0.02), 0.32, 0.8, 2500.0, 0.35), tendon=H.mat_fibres("Tendon", (0.92, 0.9, 0.84), (0.72, 0.68, 0.6), 0.25, 0.9, 6000.0, 0.2),
    poulie=mat("Poulie", (0.9, 0.85, 0.78), 0.35), artere=mat("Artere", (0.55, 0.02, 0.02), 0.2),
    nerf=H.mat_fibres("Nerf", (0.93, 0.82, 0.5), (0.75, 0.62, 0.35), 0.35, 0.5, 3000.0, 0.2), capteur=mat_emission("Capteur", (1.0, 0.92, 0.6), 6.0),
    graisse=mat("Graisse", (0.95, 0.75, 0.32), 0.25, bruit=0.15, echelle=900.0), ongle=mat("Ongle", (0.72, 0.45, 0.4), 0.15),
    fantome=mat_emission("Fantome", (0.1, 0.75, 1.0), 4.0), cheveu=mat("Cheveu", (0.08, 0.05, 0.03), 0.3),
    balle=mat("BalleAntiStress", (0.85, 0.05, 0.08), 0.45),
    blanc=mat("BlancLabo", (0.5, 0.52, 0.55), 0.3), sol=mat("SolLabo", (0.03, 0.035, 0.04), 0.15, bruit=0.05, echelle=4.0),
    mur=mat("MurLabo", (0.07, 0.08, 0.09), 0.5), verre=mat("VerreLabo", (0.85, 0.92, 1.0), 0.02, alpha=0.18),
    led=mat_emission("LedBleue", (0.15, 0.55, 1.0), 10.0), led_b=mat_emission("LedBlanche", (1.0, 1.0, 1.0), 12.0),
    ecran=mat_emission("Ecran", (0.05, 0.35, 0.6), 2.5), metal=mat("MetalBrosse", (0.6, 0.61, 0.63), 0.25, metal=1.0),
    noir=mat("NoirLabo", (0.03, 0.03, 0.035), 0.4), bois=mat("BoisClair", (0.62, 0.45, 0.28), 0.5, bruit=0.2, echelle=30.0),
)
P(M["cart"]).inputs["Coat Weight"].default_value = 1.0; P(M["cart"]).inputs["Subsurface Weight"].default_value = 0.5
P(M["ongle"]).inputs["Coat Weight"].default_value = 1.0; P(M["ongle"]).inputs["Subsurface Weight"].default_value = 0.4
P(M["graisse"]).inputs["Subsurface Weight"].default_value = 0.6; P(M["graisse"]).inputs["Coat Weight"].default_value = 0.8
for nm in ("artere",):
    P(M[nm]).inputs["Coat Weight"].default_value = 0.6; P(M[nm]).inputs["Coat Roughness"].default_value = 0.08
for nm in ("artere", "nerf", "os"):
    P(M[nm]).inputs["Emission Color"].default_value = {"artere": (1.0, 0.1, 0.05, 1), "nerf": (1.0, 0.85, 0.4, 1), "os": (1.0, 0.25, 0.05, 1)}[nm]
peau = H.mat_peau()

ciel_vif(0.6, nuages=False)
cam, cvise = camera(45)

# ------------------------------------------------------------------ decor : laboratoire de bio-ingenierie
boite("SolLabo", -8, 8, -8, 8, -0.05, 0.0, M["sol"])
boite("MurFond", -8, 8, 4.0, 4.2, 0, 4.5, M["mur"]); boite("MurG", -6.2, -6.0, -8, 4.2, 0, 4.5, M["mur"]); boite("MurD", 6.0, 6.2, -8, 4.2, 0, 4.5, M["mur"])
boite("Plafond", -8, 8, -8, 4.2, 4.5, 4.6, M["mur"])
for x in (-4, -1.5, 1.5, 4):
    boite("PanneauLumineux", x - 0.6, x + 0.6, -1.0, 1.0, 4.45, 4.49, M["led_b"])
for x in (-5.0, -2.5, 0.0, 2.5, 5.0):                    # cloison vitree au fond, chants LED bleus
    boite("Vitre", x - 1.2, x + 1.2, 2.5, 2.52, 0.0, 2.6, M["verre"])
    boite("Chant", x - 1.22, x - 1.18, 2.49, 2.53, 0.0, 2.6, M["led"])
boite("ChantHaut", -6, 6, 2.49, 2.53, 2.6, 2.63, M["led"])
for (x, y, rz) in ((-2.6, 1.6, 0), (2.6, 1.6, 0), (-3.4, -1.2, R(90))):       # paillasses
    b = vide("Paillasse", (x, y, 0)); b.rotation_euler = (0, 0, rz)
    o = boite("Plan", -1.2, 1.2, -0.4, 0.4, 0.88, 0.92, M["blanc"], parent=b)
    boite("Caisson", -1.15, 1.15, -0.36, 0.36, 0.0, 0.86, M["blanc"], parent=b)
    for k in range(3):
        boite("Poignee", -0.9 + 0.8 * k, -0.6 + 0.8 * k, -0.37, -0.36, 0.75, 0.77, M["metal"], parent=b)
    for k in range(6):                                                         # verrerie
        r_ = random.uniform(0.025, 0.05); h_ = random.uniform(0.1, 0.25)
        cylindre("Flacon", (-1.0 + 0.38 * k, 0.15, 0.92 + h_ / 2), r_, h_, M["verre"], 24, parent=b)
        cylindre("Liquide", (-1.0 + 0.38 * k, 0.15, 0.92 + h_ * 0.25), r_ * 0.92, h_ * 0.45, [M["led"], M["artere"], M["nerf"]][k % 3], 24, parent=b)
    o = boite("Ecran", -0.4, 0.4, 0.25, 0.27, 1.05, 1.5, M["ecran"], parent=b)
    boite("CadreEcran", -0.42, 0.42, 0.27, 0.29, 1.03, 1.52, M["noir"], parent=b)
    cylindre("PiedEcran", (0, 0.3, 0.98), 0.02, 0.12, M["metal"], 12, parent=b)
if REAL:
    for (nom, loc, rz, hh) in (("industrial_microscope", (2.2, 1.6, 0.92), R(200), 0.45), ("chemistry_set", (-2.9, 1.6, 0.92), R(10), 0.25),
                               ("metal_stool_01", (1.2, 1.0, 0), R(30), 0.65)):
        try:
            realiste.instance(nom, loc, rz, hauteur=hh)
        except Exception as e:
            print("modele", nom, e)
# piedestal + support d'avant-bras
Z0 = 1.12
ped = vide("Piedestal", (0, 0, 0))
cylindre("Colonne", (0, -0.05, 0.5), 0.14, 1.0, M["blanc"], 64, parent=ped)
cylindre("Plateau", (0, 0.0, 1.015), 0.32, 0.03, M["noir"], 96, parent=ped)
cylindre("BagueLed", (0, 0.0, 1.005), 0.323, 0.008, M["led"], 96, parent=ped)
cylindre("Socle", (0, -0.05, 0.02), 0.22, 0.04, M["metal"], 64, parent=ped)
manchon = H.tourne("Manchon", [(-0.36, 0.0), (-0.355, 0.05), (-0.22, 0.05), (-0.215, 0.046), (-0.216, 0.0)], M["blanc"], ped, segs=48)
manchon.location = (0, 0, Z0)
bague = H.tourne("BagueManchon", [(-0.2172, 0.039), (-0.2168, 0.0505), (-0.2132, 0.0505), (-0.2128, 0.039)], M["led"], ped, segs=48)
bague.location = (0, 0, Z0)
boite("Pied", -0.03, 0.03, -0.31, -0.25, 1.03, Z0 - 0.045, M["blanc"], parent=ped)
courbe("Cable", [(0, -0.36, Z0), (0, -0.45, Z0 - 0.05), (0.05, -0.5, 0.6), (0.08, -0.6, 0.0)], 0.008, M["noir"])
# eclairage studio
for (loc, rot, e, sz, coul) in (((0.5, -0.6, 1.9), (R(40), 0, R(35)), 45, 0.6, (1.0, 0.93, 0.85)), ((-0.7, -0.2, 1.6), (R(55), 0, R(-70)), 6, 0.9, (0.85, 0.92, 1.0)),
                                ((0.0, 0.8, 1.5), (R(-55), 0, 0), 25, 0.5, (0.8, 0.9, 1.0))):
    la = bpy.data.lights.new("Studio", "AREA"); la.energy = e; la.size = sz; la.color = coul
    lo = bpy.data.objects.new("Studio", la); col().objects.link(lo); lo.location = loc; lo.rotation_euler = rot

# ------------------------------------------------------------------ la main
h = H.Main("Main", M, (0, 0, Z0))
rt = h.root
rt.rotation_mode = "XYZ"
QY = Quaternion((0, 0, 1), math.pi / 2)
def pt(e, loc):
    return e.matrix_world @ Vector(loc)
bpy.context.view_layer.update()

# muscles de l'avant-bras (flechisseurs cote paume, extenseurs cote dos)
mus_f, mus_e = [], []
for k, (x, z, r, L, y0) in enumerate(((-0.014, -0.016, 0.0095, 0.17, -0.235), (0.0, -0.019, 0.0105, 0.18, -0.24), (0.014, -0.016, 0.009, 0.16, -0.23),
                                      (-0.007, -0.009, 0.007, 0.15, -0.22), (0.008, -0.009, 0.007, 0.15, -0.22))):
    m_ = H.tourne("Flechisseur", H.profil_muscle(L, r), M["muscle"], rt, ecrase=0.7); m_.location = (x, y0, z); mus_f.append(m_)
for k, (x, z, r, L, y0) in enumerate(((-0.016, 0.013, 0.0085, 0.16, -0.23), (0.0, 0.015, 0.009, 0.17, -0.235), (0.015, 0.012, 0.008, 0.15, -0.225))):
    m_ = H.tourne("Extenseur", H.profil_muscle(L, r), M["muscle"], rt, ecrase=0.7); m_.location = (x, y0, z); mus_e.append(m_)
# muscles du pouce (eminence thenar) + hypothenar + interosseux
thenar = []
for (loc, sc) in (((-0.026, 0.045, -0.008), (0.011, 0.02, 0.008)), ((-0.018, 0.05, -0.011), (0.009, 0.018, 0.006)), ((-0.03, 0.035, -0.004), (0.008, 0.016, 0.007))):
    o = sphere("Thenar", loc, 1.0, M["muscle"], 3, parent=rt); o.scale = sc; o.rotation_euler = (0, 0, R(35)); thenar.append(o)
hypo = sphere("Hypothenar", (0.024, 0.045, -0.008), 1.0, M["muscle"], 3, parent=rt); hypo.scale = (0.008, 0.024, 0.007)
# muscles "dans les doigts" (mauvaise idee : doigts trop gros)
gros = []
for d in H.DOIGTS[1:]:
    for k in (1, 2):
        e = h.art[(d, k)]; L = H.RAYONS[d]["L"][k - 1]
        o = sphere("GrosMuscle", (0, L * 0.5, -0.002), 1.0, M["muscle"], 3, parent=e); o.scale = (0.016, L * 0.55, 0.014); gros.append(o)

# tendons flechisseurs : version 'corde d'arc' (sans poulies) et version guidee (avec poulies)
def tendon_doigt(d, guide=True, cote=-1):
    rd = H.RAYONS[d]; e0 = h.art[(d, 0)]
    Lm = (Vector(rd["mcp"]) - Vector(rd["base"])).length
    zo = cote * (rd["r"] * 1.25)
    pts, anc = [], []
    x0 = rd["base"][0] * 0.6
    pts += [Vector((x0, -0.07, cote * 0.012)), Vector((x0, -0.02, cote * 0.011)), Vector((x0 * 0.9, 0.005, cote * 0.01))]; anc += [None, None, None]
    pts.append(pt(e0, (0, Lm * 0.35, zo * 1.1)) - rt.matrix_world.translation); anc.append(e0)
    pts.append(pt(e0, (0, Lm, zo)) - rt.matrix_world.translation); anc.append(e0)
    n = len(rd["L"])
    for k in range(n):
        e = h.art[(d, k + 1)]; L = rd["L"][k]; rr = rd["r"] * (0.95 - 0.12 * k) * 1.25
        if guide:
            pts.append(pt(e, (0, L * 0.5, cote * rr)) - rt.matrix_world.translation); anc.append(e)
        if k == n - 1 or guide:
            pts.append(pt(e, (0, L * (0.85 if k == n - 1 else 1.0), cote * rr * 0.9)) - rt.matrix_world.translation); anc.append(e)
    # coordonnees locales de la racine
    inv = rt.matrix_world.to_3x3().inverted()
    pl = [tuple(inv @ p) for p in pts]
    o = H.tuyau("Tendon", pl, 0.0016 if d != "pouce" else 0.0018, M["tendon"], rt, ordre=3 if guide else 2, res=10)
    H.accrocher(o, anc)
    return o
tend_g = [tendon_doigt(d, True) for d in H.DOIGTS]
tend_ext = [tendon_doigt(d, True, cote=1) for d in H.DOIGTS]
tend_arc = tendon_doigt("index", False)
# poulies annulaires sur les phalanges
poulies = []
for d in H.DOIGTS:
    rd = H.RAYONS[d]
    e0 = h.art[(d, 0)]; Lm = (Vector(rd["mcp"]) - Vector(rd["base"])).length
    poulies.append(H.bande("Poulie", rd["r"] * 1.3, 0.006, M["poulie"], (0, Lm * 0.9, 0), e0))
    for k in range(len(rd["L"]) - 1):
        e = h.art[(d, k + 1)]; L = rd["L"][k]; rr = rd["r"] * (0.95 - 0.12 * k) * 1.3
        for u in ((0.3, 0.7) if k == 0 else (0.5,)):
            poulies.append(H.bande("Poulie", rr, 0.005, M["poulie"], (0, L * u, 0), e))

# arteres : radiale + cubitale, arcade palmaire, arteres digitales
def courbe_acc(nom, pts_anc, r, m, ordre=3):
    inv = rt.matrix_world.inverted()
    pl, anc = [], []
    for (p, a) in pts_anc:
        if a is None:
            pl.append(tuple(Vector(p)))
        else:
            pl.append(tuple(inv @ (a.matrix_world @ Vector(p))))
        anc.append(a)
    o = H.tuyau(nom, pl, r, m, rt, ordre=ordre, res=8)
    H.accrocher(o, anc)
    return o
art_av = [courbe_acc("ArtereRadiale", [((-0.016, -0.22, -0.02), None), ((-0.018, -0.1, -0.017), None), ((-0.02, -0.01, -0.014), None), ((-0.022, 0.03, -0.012), None), ((-0.012, 0.062, -0.012), None)], 0.0018, M["artere"]),
          courbe_acc("ArtereCubitale", [((0.016, -0.22, -0.02), None), ((0.017, -0.1, -0.018), None), ((0.018, -0.01, -0.015), None), ((0.016, 0.04, -0.013), None), ((0.004, 0.066, -0.013), None)], 0.0018, M["artere"])]
arcade = courbe_acc("ArcadePalmaire", [((0.016, 0.04, -0.013), None), ((0.008, 0.068, -0.0135), None), ((-0.004, 0.072, -0.0135), None), ((-0.016, 0.066, -0.013), None), ((-0.022, 0.03, -0.012), None)], 0.0016, M["artere"])
digit_a, digit_n, nerfs, capteurs = [], [], [], []
for d in H.DOIGTS:
    rd = H.RAYONS[d]; e0 = h.art[(d, 0)]; Lm = (Vector(rd["mcp"]) - Vector(rd["base"])).length
    n = len(rd["L"])
    for sgn in (-1, 1):
        pa = [((sgn * rd["r"] * 0.7, Lm * 0.45, -rd["r"] * 1.4), e0), ((sgn * rd["r"] * 0.9, Lm, -rd["r"] * 1.2), e0)]
        pn = [((sgn * rd["r"] * 0.4, Lm * 0.45, -rd["r"] * 1.6), e0), ((sgn * rd["r"] * 1.0, Lm, -rd["r"] * 1.1), e0)]
        for k in range(n):
            e = h.art[(d, k + 1)]; L = rd["L"][k]; rr = rd["r"] * (0.95 - 0.12 * k)
            pa.append(((sgn * rr * 1.15, L * 0.5, -rr * 0.7), e)); pn.append(((sgn * rr * 1.2, L * 0.55, -rr * 0.4), e))
        pa.append(((sgn * 0.001, rd["L"][-1] * 0.85, -rd["r"] * 0.4), h.art[(d, n)]))
        digit_a.append(courbe_acc("ArtereDigitale", pa, 0.0007, M["artere"]))
        digit_n.append(courbe_acc("NerfDigital", pn, 0.0006, M["nerf"]))
    # capteurs (corpuscules) au bout des doigts
    me = bpy.data.meshes.new("Capteurs"); bm = bmesh.new(); random.seed(hash(d) % 1000)
    L = rd["L"][-1]; rr = rd["r"] * 0.75
    for k in range(70):
        a = random.uniform(R(200), R(340)); yy = random.uniform(0.25, 0.95) * L
        rad = rr * random.uniform(1.05, 1.2)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.00012, 0.00025),
                                   matrix=Matrix.Translation((rad * math.cos(a), yy, rad * math.sin(a))))
    bm.to_mesh(me); bm.free()
    capteurs.append(nouveau("Capteurs", me, M["capteur"], h.art[(d, n)]))
nerfs = [courbe_acc("NerfMedian", [((0.0, -0.22, -0.022), None), ((0.0, -0.1, -0.02), None), ((0.0, 0.0, -0.016), None), ((-0.004, 0.04, -0.014), None), ((-0.01, 0.06, -0.014), None)], 0.0022, M["nerf"]),
         courbe_acc("NerfCubital", [((0.02, -0.22, -0.018), None), ((0.021, -0.1, -0.016), None), ((0.02, 0.0, -0.014), None), ((0.022, 0.04, -0.012), None), ((0.026, 0.06, -0.011), None)], 0.0018, M["nerf"]),
         courbe_acc("NerfRadial", [((-0.02, -0.22, 0.012), None), ((-0.022, -0.1, 0.012), None), ((-0.024, 0.0, 0.01), None), ((-0.03, 0.03, 0.008), None), ((-0.04, 0.05, 0.004), None)], 0.0016, M["nerf"])]
# coussinets adipeux de la paume
graisse = []
for (loc, sc) in (((0.0, 0.03, -0.016), (0.018, 0.016, 0.006)), ((-0.024, 0.045, -0.014), (0.012, 0.018, 0.006)), ((0.024, 0.05, -0.014), (0.01, 0.022, 0.006)),
                  ((-0.022, 0.097, -0.012), (0.009, 0.008, 0.005)), ((-0.003, 0.1, -0.012), (0.009, 0.008, 0.005)), ((0.015, 0.096, -0.012), (0.009, 0.008, 0.005)), ((0.03, 0.087, -0.011), (0.008, 0.007, 0.005))):
    o = sphere("Coussinet", loc, 1.0, M["graisse"], 3, parent=rt); o.scale = sc; graisse.append(o)
# ongles
ongles = []
for d in H.DOIGTS:
    rd = H.RAYONS[d]; n = len(rd["L"]); L = rd["L"][-1]; rr = rd["r"] * (0.95 - 0.12 * (n - 1))
    rf = {"pouce": 0.0105, "index": 0.0095, "majeur": 0.0098, "annulaire": 0.0092, "auriculaire": 0.0082}[d] * (1 - 0.09 * (n - 1))
    o = sphere("Ongle", (0, L * 0.62, rf * 0.98 - 0.0015), 1.0, M["ongle"], 3, parent=h.art[(d, n)])
    o.scale = (rf * 0.68, L * 0.4, 0.0009); o.rotation_euler = (R(-6), 0, 0); ongles.append(o)

# ------------------------------------------------------------------ peau (metaballs) + empreintes
K = 1 / 0.575
peau_el = []           # (objet, rayon final, instant de croissance)
def element(parent, typ, co, Rr, sx=0.0, rot=None, ech=None):
    mb = bpy.data.metaballs.new("Peau"); mb.resolution = 0.005; mb.render_resolution = 0.0016; mb.threshold = 0.6
    ob = bpy.data.objects.new("Peau", mb); col().objects.link(ob); ob.parent = parent
    el = mb.elements.new(type=typ); el.radius = Rr; el.stiffness = 2.0; el.co = co
    if typ == "CAPSULE": el.size_x = sx
    if rot is not None: el.rotation = rot
    if ech: ob.scale = ech
    mb.materials.append(peau)
    peau_el.append([ob, Rr, 0.0])
    return ob
element(rt, "CAPSULE", (0.0, -0.13, -0.002), 0.027 * K, 0.11, rot=QY, ech=(1, 1, 0.85))          # avant-bras
element(rt, "CAPSULE", (0.002, 0.022, -0.002), 0.017 * K, 0.014, ech=(1, 1, 0.7))                 # talon
element(rt, "CAPSULE", (-0.022, 0.04, -0.006), 0.012 * K, 0.012, rot=Quaternion((0, 0, 1), R(55)), ech=(1, 1, 0.8))
for d in H.DOIGTS:
    rd = H.RAYONS[d]; e0 = h.art[(d, 0)]
    Lm = (Vector(rd["mcp"]) - Vector(rd["base"])).length
    if d != "pouce":
        element(e0, "CAPSULE", (0, Lm * 0.5, -0.001), 0.0135 * K, Lm * 0.42, rot=QY, ech=(1, 1, 0.62))
    else:
        element(e0, "CAPSULE", (0, Lm * 0.5, -0.002), 0.0125 * K, Lm * 0.4, rot=QY)
    rf = {"pouce": 0.0105, "index": 0.0095, "majeur": 0.0098, "annulaire": 0.0092, "auriculaire": 0.0082}[d]
    for k, L in enumerate(rd["L"]):
        element(h.art[(d, k + 1)], "CAPSULE", (0, L * 0.5, -0.0015), rf * (1 - 0.09 * k) * K, L * 0.5 - 0.001, rot=QY)
# empreintes digitales : anneaux concentriques en relief sur la pulpe, centres sur des empties
N_, L_ = peau.node_tree.nodes, peau.node_tree.links
bsdf = P(peau); bump0 = bsdf.inputs["Normal"].links[0].from_node
somme = None
for d in H.DOIGTS:
    rd = H.RAYONS[d]; n = len(rd["L"]); L = rd["L"][-1]
    c = vide("CentreEmpreinte", (0, L * 0.55, -0.01), h.art[(d, n)])
    tc = N_.new("ShaderNodeTexCoord"); tc.object = c
    dist = N_.new("ShaderNodeVectorMath"); dist.operation = "LENGTH"; L_.new(tc.outputs["Object"], dist.inputs[0])
    wv = N_.new("ShaderNodeMath"); wv.operation = "SINE"
    mul = N_.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = TAU / 0.00045
    L_.new(dist.outputs["Value"], mul.inputs[0]); L_.new(mul.outputs[0], wv.inputs[0])
    msk = N_.new("ShaderNodeMapRange"); msk.inputs["From Min"].default_value = 0.0185; msk.inputs["From Max"].default_value = 0.0135
    L_.new(dist.outputs["Value"], msk.inputs["Value"])
    pr = N_.new("ShaderNodeMath"); pr.operation = "MULTIPLY"; L_.new(wv.outputs[0], pr.inputs[0]); L_.new(msk.outputs["Result"], pr.inputs[1])
    if somme is None:
        somme = pr
    else:
        ad = N_.new("ShaderNodeMath"); ad.operation = "ADD"; L_.new(somme.outputs[0], ad.inputs[0]); L_.new(pr.outputs[0], ad.inputs[1]); somme = ad
def _ajoute(nd, gain):
    global somme
    g = N_.new("ShaderNodeMath"); g.operation = "MULTIPLY"; g.inputs[1].default_value = gain; L_.new(nd.outputs[0], g.inputs[0])
    ad = N_.new("ShaderNodeMath"); ad.operation = "ADD"; L_.new(somme.outputs[0], ad.inputs[0]); L_.new(g.outputs[0], ad.inputs[1]); somme = ad
def _plis(objet, demi, pas, decal=(0, 0, 0), ang=0.0, distor=3.0):
    """sillons paralleles a x, dans une bande |y| < demi autour de l'objet"""
    tc = N_.new("ShaderNodeTexCoord"); tc.object = objet
    mp = N_.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = decal; mp.inputs["Rotation"].default_value = (0, 0, R(ang))
    L_.new(tc.outputs["Object"], mp.inputs["Vector"])
    sp = N_.new("ShaderNodeSeparateXYZ"); L_.new(mp.outputs[0], sp.inputs[0])
    wv = N_.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = 1.0 / pas; wv.inputs["Distortion"].default_value = distor; wv.inputs["Detail Scale"].default_value = 2.0
    L_.new(mp.outputs[0], wv.inputs["Vector"])
    ab = N_.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L_.new(sp.outputs[1], ab.inputs[0])
    mk = N_.new("ShaderNodeMapRange"); mk.inputs["From Min"].default_value = demi; mk.inputs["From Max"].default_value = demi * 0.4
    L_.new(ab.outputs[0], mk.inputs["Value"])
    pw = N_.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 6.0; L_.new(wv.outputs["Fac"], pw.inputs[0])
    ml = N_.new("ShaderNodeMath"); ml.operation = "MULTIPLY"; L_.new(pw.outputs[0], ml.inputs[0]); L_.new(mk.outputs["Result"], ml.inputs[1])
    return ml
for d in H.DOIGTS:
    for k in range(1, len(H.RAYONS[d]["L"]) + 1):
        _ajoute(_plis(h.art[(d, k)], 0.0045 if k > 1 else 0.006, 0.0011), -1.6)
for (yy, ang) in ((0.062, 12), (0.078, -6), (0.04, 55)):       # lignes de la paume (coeur, tete, vie)
    _ajoute(_plis(rt, 0.0012, 0.004, (0, -yy, 0), ang, 1.0), -2.5)
bp2 = N_.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.5; bp2.inputs["Distance"].default_value = 0.00012
L_.new(somme.outputs[0], bp2.inputs["Height"]); L_.new(bump0.outputs["Normal"], bp2.inputs["Normal"]); L_.new(bp2.outputs["Normal"], bsdf.inputs["Normal"])

# ------------------------------------------------------------------ outils d'animation
def montrer(ob, t_on, t_off=None):
    for o in [ob] + list(ob.children_recursive):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        if t_on is not None:
            o.hide_render = False; o.keyframe_insert("hide_render", frame=max(1, f(t_on)))
        if t_off is not None:
            o.hide_render = True; o.keyframe_insert("hide_render", frame=f(t_off))
        for fc in _fcurves(o):
            if fc.data_path == "hide_render":
                for k in fc.keyframe_points: k.interpolation = "CONSTANT"
def arrive(ob, t, d=0.5, depuis=(0, 0, 0.08), t_off=None):
    base = Vector(ob.location)
    cle(ob, "location", t, base + Vector(depuis)); cle(ob, "location", t + d, base, "CUBIC", "EASE_OUT")
    for fc in _fcurves(ob):
        if fc.data_path == "location":
            for k in fc.keyframe_points:
                if int(round(k.co.x)) == f(t): k.interpolation = "CUBIC"; k.easing = "EASE_OUT"
    montrer(ob, t, t_off)
def gonfle(ob, t, d=0.35, t_off=None):
    e = tuple(ob.scale)
    cle(ob, "scale", t, (0, 0, 0)); cle(ob, "scale", t + d, e, "BACK", "EASE_OUT")
    montrer(ob, t, t_off)
def pousse(ob, t, d=0.8, t_off=None):
    """courbe qui pousse le long de son trajet (bevel factor)"""
    cu = ob.data
    cu.bevel_factor_start = 0.0; cu.bevel_factor_end = 0.0; cu.keyframe_insert("bevel_factor_end", frame=f(t))
    cu.bevel_factor_end = 1.0; cu.keyframe_insert("bevel_factor_end", frame=f(t + d))
    montrer(ob, t, t_off)
def cle_input(inp, t, v):
    inp.default_value = v; inp.keyframe_insert("default_value", frame=f(t))
def lisse01(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)

# ------------------------------------------------------------------ poses de la main
PO = H.POSES
def pose(nom_ou_dict, t):
    h.pose(PO[nom_ou_dict] if isinstance(nom_ou_dict, str) else nom_ou_dict, f(t))
seq = [(0, "repos"), (1.0, "plat"), (2.2, "repos"), (t_crush - 0.25, "repos"), (t_crush + 0.15, "poing"), (t_but - 0.1, "poing"), (t_but + 0.4, "repos"),
       (t_bend, "repos"), (t_bend + 0.5, "poing"), (t_bend + 1.1, "plat"), (t_bend + 1.7, "serre"), (t_bones - 0.1, "repos"),
       (t_grind - 0.1, "repos"), (t_grind + 0.4, "serre"), (t_grind + 0.9, "repos"), (t_grind + 1.4, "serre"), (t_cap - 0.3, "repos"),
       (t_strings - 0.2, "repos"), (t_strings + 0.35, "index_tire"), (t_strings + 0.8, "repos"),
       (t_snap - 0.3, "repos"), (t_snap + 0.2, "index_tire"), (t_bow + 0.6, "index_tire"), (t_strap - 0.1, "repos"),
       (t_pulleys + 0.1, "repos"), (t_pulleys + 0.5, "index_tire"), (t_secret - 0.2, "repos"),
       (t_swing + 0.2, "repos"), (t_swing + 0.6, H.opposition(1)), (t_swing + 1.1, H.opposition(2)), (t_swing + 1.6, H.opposition(3)), (t_swing + 2.1, H.opposition(4)),
       (t_grip - 0.4, "repos"), (t_grip, "serre"), (t_fuel, "serre"), (t_fuel + 0.5, "repos"),
       (t_thin, "repos"), (t_thin + 0.4, "poing"), (t_back + 0.4, "plat"), (t_print - 0.2, "repos"),
       (t_brain, "repos"), (t_brain + 0.2, "plat"), (t_brain + 0.4, "repos"), (t_squeeze - 0.4, "repos"), (t_squeeze + 0.1, "serre"), (t_squeeze + 0.6, "serre"),
       (t_bravo + 0.6, "repos"), (DUREE, "repos")]
for (t, p) in seq:
    pose(p, t)
# orientation de la main (paume vers le haut pour la paume, les arcades, les coussinets)
ROT = [(0, 0), (t_tendons - 0.3, 0), (t_tendons + 0.4, 160), (t_strings - 0.3, 160), (t_strings + 0.2, 0), (t_strap - 0.4, 0),
       (t_secret - 0.5, 0), (t_secret, 150), (t_arteries - 0.5, 150), (t_arteries, 175), (t_tip - 0.6, 175), (t_tip, 120), (t_protect, 120), (t_pads - 0.3, 178),
       (t_thin - 0.2, 178), (t_thin + 0.4, 0), (t_print - 0.5, 0), (t_print - 0.1, 140), (t_nail - 0.5, 140), (t_nail - 0.1, 10), (DUREE, 10)]
for (t, a) in ROT:
    cle(rt, "rotation_euler", t, (0, R(a), 0))

# ------------------------------------------------------------------ chronologie de construction
T_FIN = None
for o in rt.children_recursive:
    if o.type in ("MESH", "CURVE"):
        o.hide_render = True
os_carpes = h.carpes; os_meta = [h.os[(d, 0)] for d in H.DOIGTS]
os_ph = {k: [h.os[(d, k)] for d in H.DOIGTS if (d, k) in h.os] for k in (1, 2, 3)}
for k, o in enumerate(h.avantbras):
    arrive(o, t_bones - 0.2 + 0.15 * k, 0.5, (0, -0.15, 0))
for k, o in enumerate(os_carpes):
    gonfle(o, t_eight + 0.12 * k, 0.3)
for k, o in enumerate(os_meta):
    arrive(o, t_five + 0.12 * k, 0.4, (0, 0.04, 0.05))
for k, o in enumerate(os_ph[1]):
    arrive(o, t_fourteen + 0.1 * k, 0.35, (0, 0.03, 0.05))
for k, o in enumerate(os_ph[2]):
    arrive(o, t_three - 0.3 + 0.08 * k, 0.35, (0, 0.03, 0.05))
for k, o in enumerate(os_ph[3]):
    arrive(o, t_three + 0.3 + 0.08 * k, 0.35, (0, 0.03, 0.05))
# usure : les os rougissent quand ils frottent
eo = P(M["os"]).inputs["Emission Strength"]
cle_input(eo, 0, 0.0); cle_input(eo, t_grind + 0.2, 0.0); cle_input(eo, t_wear, 1.5); cle_input(eo, t_cap, 1.5); cle_input(eo, t_cart, 0.0)
for k, o in enumerate(h.cart):
    gonfle(o, t_cap + 0.03 * k, 0.3)
for k, o in enumerate(h.capsules):
    gonfle(o, t_bathed + 0.02 * k, 0.4, t_skin)
for k, o in enumerate(h.lig):
    gonfle(o, t_tie + 0.015 * k, 0.3)
for k, o in enumerate(gros):
    gonfle(o, t_put + 0.05 * k, 0.4, t_keep)
for k, o in enumerate(mus_f + mus_e):
    gonfle(o, t_keep + 0.25 + 0.08 * k, 0.45)
for k, o in enumerate(tend_g):
    pousse(o, t_pull + 0.1 * k, 0.9, t_pulled - 0.05 if o is tend_g[1] else None)
for k, o in enumerate(tend_ext):
    pousse(o, t_tendons + 0.1 * k, 0.8)
montrer(tend_arc, t_pulled - 0.05, t_strap + 0.6)
montrer(tend_g[1], t_strap + 0.6)
for k, o in enumerate(poulies):
    gonfle(o, t_strap + 0.15 + 0.03 * k, 0.3)
for k, o in enumerate(thenar):
    gonfle(o, t_thumb + 0.3 + 0.15 * k, 0.4)
gonfle(hypo, t_thumb + 0.8, 0.4)
for k, o in enumerate(art_av):
    pousse(o, t_arteries + 0.1 * k, 1.0)
pousse(arcade, t_arches, 0.9)
for k, o in enumerate(digit_a):
    pousse(o, t_feeding - 0.2 + 0.05 * k, 0.7)
for k, o in enumerate(nerfs):
    pousse(o, t_nerves + 0.15 * k, 0.9)
for k, o in enumerate(digit_n):
    pousse(o, t_branch + 0.04 * k, 0.7)
for k, o in enumerate(capteurs):
    gonfle(o, t_sensors - 0.4 + 0.1 * k, 0.4, t_skin + 0.6)
for k, o in enumerate(graisse):
    gonfle(o, t_pads - 0.2 + 0.08 * k, 0.4)
for k, o in enumerate(ongles):
    gonfle(o, t_nail - 0.1 + 0.08 * k, 0.3)
    o.hide_render = False; o.keyframe_insert("hide_render", frame=1); o.hide_render = True; o.keyframe_insert("hide_render", frame=f(t_but))
    for fc in _fcurves(o):
        for kp in fc.keyframe_points:
            if fc.data_path == "hide_render": kp.interpolation = "CONSTANT"
    cle(o, "scale", t_but, tuple(o.scale))

# pouls dans les arteres, signaux dans les nerfs
ea = P(M["artere"]).inputs["Emission Strength"]; en = P(M["nerf"]).inputs["Emission Strength"]
cle_input(ea, 0, 0.0); cle_input(en, 0, 0.0)
t = t_arches
while t < t_tip:
    cle_input(ea, t, 0.0); cle_input(ea, t + 0.12, 2.5); cle_input(ea, t + 0.45, 0.0); t += 0.85
cle_input(en, t_sensors - 0.2, 0.0)
t = t_sensors
while t < t_protect:
    cle_input(en, t, 0.3); cle_input(en, t + 0.15, 3.0); cle_input(en, t + 0.4, 0.3); t += 0.6
cle_input(en, t_protect + 0.2, 0.0)
ec = M["capteur"].node_tree.nodes["Emission"].inputs[1]
cle_input(ec, 0, 6.0); cle_input(ec, t_hair, 6.0); cle_input(ec, t_hair + 0.2, 25.0); cle_input(ec, t_hair + 0.8, 6.0)
# un cheveu sur la paillasse de verre sous le doigt (gros plan)
Li = H.RAYONS["index"]["L"][-1]
cheveu = courbe("Cheveu", [(-0.014, Li * 0.55, -0.0095), (0.0, Li * 0.6, -0.0101), (0.014, Li * 0.66, -0.0095)], 0.00006, M["cheveu"], parent=h.art[("index", 3)])
montrer(cheveu, t_tip - 0.3, t_protect + 0.3)

# peau : croissance du poignet vers le bout des doigts
s.frame_set(1); bpy.context.view_layer.update()
for (ob, Rr, _) in peau_el:
    c = ob.matrix_world.translation
    d = (c - rt.matrix_world.translation).length
    tg = t_skin - 0.2 + 7.0 * max(0.0, c.y - rt.matrix_world.translation.y + 0.06)
    if os.environ.get("DBG"): print("TG", ob.name, round(d, 3), round(tg, 2))
    el = ob.data.elements[0]
    for (tt, rr) in ((0, Rr), (t_but - 0.05, Rr), (t_but, 0.0), (tg, 0.0), (tg + 0.6, Rr)):
        el.radius = rr; ob.data.keyframe_insert("elements[0].radius", frame=max(1, f(tt)))
# coussinets et organes internes caches une fois la peau formee (evite les surfaces inutiles)

# une fois la peau complete, on cache tout l'interieur (rien ne depasse, rendu plus rapide)
T_CACHE = t_thin + 0.3
garder = set(ongles + [balle_ph for balle_ph in []])
for o in list(rt.children_recursive):
    if o.type in ("MESH", "CURVE") and o not in garder and not o.name.startswith(("Ongle", "Balle")):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=f(T_CACHE))
        for fc in _fcurves(o):
            if fc.data_path == "hide_render":
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
# ------------------------------------------------------------------ hologramme de la main finie (fil de fer)
bpy.context.view_layer.update()
s.frame_set(1)
dg = bpy.context.evaluated_depsgraph_get()
base = bpy.data.objects["Peau"]
me = bpy.data.meshes.new_from_object(base.evaluated_get(dg), depsgraph=dg)
fant = bpy.data.objects.new("Hologramme", me); col().objects.link(fant)
me.materials.clear(); me.materials.append(M["fantome"])
fant.matrix_world = base.matrix_world.copy()
w = fant.modifiers.new("fil", "WIREFRAME"); w.thickness = 0.0006
pivot = vide("PivotHolo", (0, 0.06, Z0 + 0.03));
bpy.context.view_layer.update()
mw = fant.matrix_world.copy(); fant.parent = pivot; fant.matrix_world = mw
cle(pivot, "rotation_euler", t_but, (0, 0, R(-25))); cle(pivot, "rotation_euler", t_bones, (0, 0, R(25)))
visible(fant, t_but, t_bones - 0.05)
cle(pivot, "scale", t_bones - 0.4, (1, 1, 1)); cle(pivot, "scale", t_bones, (0, 0, 0), "BACK", "EASE_IN")
# squelette lumineux qui plie (probleme : plier a beaucoup d'endroits)
batons = []
for d in H.DOIGTS:
    n = len(H.RAYONS[d]["L"])
    chaine = [h.art[(d, k)] for k in range(n + 2)]
    o = courbe_acc("Baton", [((0, 0, 0), e) for e in chaine], 0.0012, M["fantome"], ordre=2)
    batons.append(o); montrer(o, t_pb - 0.2, t_bones + 0.2)
    for e in chaine:
        sp = sphere("Noeud", (0, 0, 0), 0.0028, M["fantome"], 2, parent=e); montrer(sp, t_pb - 0.2, t_bones + 0.2)
o = courbe_acc("BatonPoignet", [((0, -0.2, 0), None), ((0, 0, 0), None)] , 0.0012, M["fantome"], ordre=2); montrer(o, t_pb - 0.2, t_bones + 0.2)

# balle anti-stress a la fin
balle = sphere("Balle", (0.0, 0.075, -0.034), 0.03, M["balle"], 4, parent=rt)
montrer(balle, t_squeeze - 0.9)
cle(balle, "scale", t_squeeze - 0.9, (0, 0, 0)); cle(balle, "scale", t_squeeze - 0.5, (1, 1, 1), "BACK", "EASE_OUT")
cle(balle, "scale", t_squeeze, (1, 1, 1)); cle(balle, "scale", t_squeeze + 0.2, (1.1, 1.08, 0.78)); cle(balle, "scale", t_bravo + 0.5, (1.1, 1.08, 0.78)); cle(balle, "scale", t_bravo + 0.9, (1, 1, 1))
# branchement au cerveau : bague et cable s'allument
el_ = M["led"].node_tree.nodes["Emission"].inputs[1]
cle_input(el_, 0, 10.0); cle_input(el_, t_plug, 10.0); cle_input(el_, t_brain, 40.0); cle_input(el_, t_brain + 0.8, 14.0)

# ------------------------------------------------------------------ camera
C = Vector((0.0, 0.05, Z0))
_cache = {}
def monde(ob, loc, t):
    k = (ob.name, tuple(loc), f(t))
    if k not in _cache:
        s.frame_set(f(t)); _cache[k] = ob.matrix_world @ Vector(loc)
    return _cache[k]
def cam_at(t):
    if t < t_but:                                                         # accroche : main finie
        a = R(-120) + 0.09 * t
        return C + Vector((0.36 * math.cos(a), 0.36 * math.sin(a), 0.2)), C + Vector((0, 0.01, -0.01)), 40
    if t < t_bones - 0.1:                                                 # hologramme + squelette lumineux
        return C + Vector((0.18, -0.38, 0.26)), C + Vector((0, 0.0, 0.0)), 40
    if t < t_five - 0.2:                                                  # carpes (gros plan)
        u = (t - t_bones) / (t_five - t_bones)
        return Vector((0.12 - 0.04 * u, -0.12, Z0 + 0.17)), Vector((0.0, 0.015, Z0)), 45
    if t < t_grind - 0.2:                                                 # metacarpiens + phalanges
        u = (t - t_five) / (t_grind - t_five)
        return C + Vector((0.2 + 0.05 * u, -0.3 + 0.02 * u, 0.24)), C + Vector((0, 0.02, 0)), 40
    if t < t_tie - 0.2:                                                   # articulation (gros plan) : usure, cartilage, liquide
        p = monde(h.art[("index", 2)], (0, 0, 0), t_cart)
        return p + Vector((0.07, -0.06, 0.06)), p, 45
    if t < t_move - 0.2:                                                  # ligaments
        return C + Vector((0.16, -0.2, 0.2)), C + Vector((0, 0.04, 0)), 42
    if t < t_keep - 0.1:                                                  # muscles trop gros dans les doigts
        return C + Vector((0.25, -0.25, 0.24)), C + Vector((0, 0.06, 0)), 40
    if t < t_strings - 0.3:                                               # muscles de l'avant-bras + tendons (large)
        u = (t - t_keep) / (t_strings - t_keep)
        return C + Vector((0.32 + 0.04 * u, -0.38, 0.12 - 0.12 * u)), C + Vector((0, -0.05, -0.01)), 34
    if t < t_strap - 0.2:                                                 # marionnette + corde d'arc (profil, cote index)
        return C + Vector((-0.3, 0.08, 0.04)), C + Vector((-0.02, 0.09, -0.02)), 40
    if t < t_secret - 0.2:                                                # poulies
        return C + Vector((-0.24, 0.16, 0.02)), C + Vector((-0.02, 0.11, 0)), 45
    if t < t_fuel - 0.2:                                                  # pouce
        return C + Vector((-0.17, 0.02, 0.24)), C + Vector((-0.035, 0.075, -0.005)), 40
    if t < t_feel - 0.2:                                                  # arteres (paume vers le haut)
        u = (t - t_fuel) / (t_feel - t_fuel)
        return C + Vector((0.12, -0.3 + 0.1 * u, 0.3)), C + Vector((0, 0.03, 0)), 38
    if t < t_tip - 0.2:                                                   # nerfs et capteurs
        u = (t - t_feel) / (t_tip - t_feel)
        return C + Vector((0.1 - 0.08 * u, -0.2 + 0.24 * u, 0.24 - 0.08 * u)), C + Vector((-0.01, 0.08 + 0.06 * u, 0)), 42
    if t < t_protect - 0.1:                                               # bout du doigt + cheveu
        p = monde(h.art[("index", 3)], (0, Li * 0.6, -0.01), t_tip + 0.5); n = monde(h.art[("index", 3)], (0, Li * 0.6, -0.05), t_tip + 0.5) - p
        return p + n.normalized() * 0.07 + Vector((0, -0.02, 0)), p, 55
    if t < t_skin - 0.2:                                                  # coussinets (paume)
        return C + Vector((0.1, -0.12, 0.28)), C + Vector((0, 0.05, 0)), 40
    if t < t_thin - 0.2:                                                  # la peau pousse (paume)
        u = (t - t_skin) / (t_thin - t_skin)
        return C + Vector((0.2, -0.3 + 0.1 * u, 0.25)), C + Vector((0, 0.0 + 0.05 * u, 0)), 38
    if t < t_print - 0.3:                                                 # dos de la main, peau fine
        return C + Vector((-0.18, -0.25, 0.26)), C + Vector((0, 0.05, 0)), 40
    if t < t_nail - 0.3:                                                  # empreinte (gros plan)
        p = monde(h.art[("index", 3)], (0, 0.01, -0.01), t_print + 0.5); n = monde(h.art[("index", 3)], (0, 0.01, -0.05), t_print + 0.5) - p
        return p + n.normalized() * 0.05 + Vector((0.01, -0.02, 0)), p, 55
    if t < t_plug - 0.1:                                                  # ongles
        return C + Vector((0.08, 0.3, 0.16)), C + Vector((0, 0.13, 0)), 45
    if t < t_bravo:                                                       # branche au cerveau, serre la balle
        u = (t - t_plug) / (t_bravo - t_plug)
        return C + Vector((0.32 - 0.05 * u, -0.42, 0.18)), C + Vector((0, -0.06 + 0.06 * u, -0.02)), 36
    u = (t - t_bravo) / (DUREE - t_bravo)                                 # felicitations : on recule
    a = R(-35) - R(25) * lisse01(u)
    rr = 0.4 + 0.3 * u
    return C + Vector((rr * math.cos(a), rr * math.sin(a), 0.16 + 0.1 * u)), C + Vector((0, 0.0, -0.02 - 0.04 * u)), 36

rendu(s, samples=12)
cam.data.clip_start = 0.005
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 11.0
for fr in range(1, f(DUREE) + 1):
    t = (fr - 1) / FPS
    p, v, lens = cam_at(t)
    p = v + (p - v) * 0.8
    cam.location = p; cam.keyframe_insert("location", frame=fr)
    cvise.location = v; cvise.keyframe_insert("location", frame=fr)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=fr)
    cam.data.dof.focus_distance = (p - v).length; cam.data.dof.keyframe_insert("focus_distance", frame=fr)
for ob in (cam, cvise):
    for fc in _fcurves(ob):
        if fc.data_path == "location":
            for k in fc.keyframe_points: k.interpolation = "CONSTANT"
s.render.use_motion_blur = False
if os.environ.get("DBG"):
    dg = bpy.context.evaluated_depsgraph_get()
    for fr in (f(60), f(45)):
        s.frame_set(fr)
        for ob in (tend_g[2], digit_a[3]):
            ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            me = ev.to_mesh()
            vs = [ob.matrix_world @ v.co for v in me.vertices]
            print(fr, ob.name, len(vs), [tuple(round(c, 3) for c in vs[i]) for i in (0, len(vs) // 2, len(vs) - 1)])
            print("  ctrl", [tuple(round(c, 3) for c in (ob.matrix_world @ p.co.xyz)) for p in ob.data.splines[0].points])
    sys.exit()
lancer(s, os.path.join(ICI, "images"))

"""Video 'How do you build a submarine' : ballasts, air comprime, coque ronde, periscope, sonar, oxygene.
python scene_sousmarin.py [--test 1,5,9] [--range 1:1081] [--out DOSSIER]"""
import sys, math, random, json, os
sys.path.insert(0, "/home/user/outils")
import bpy, bmesh
from mathutils import Vector
from commun import *
from commun import _fcurves
R = math.radians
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

DUREE = 45.0
s = init(DUREE, graine=31)
REAL = os.environ.get("REALISTE") == "1"
if REAL:
    import realiste
    realiste.REMPLACE["Falaise"] = lambda m: realiste._pbr(m, "aerial_rocks_02", 25.0, relief=0.8)
    realiste.REMPLACE["BetonJetee"] = lambda m: realiste._pbr(m, "concrete_floor_worn_001", 4.0, relief=0.4)
    realiste.REMPLACE["Sable"] = lambda m: realiste._pbr(m, "aerial_beach_01", 6.0, relief=0.4)
    realiste.REMPLACE["Planche"] = lambda m: realiste._pbr(m, "brown_planks_05", 1.5, relief=0.4)

# ------------------------------------------------------------------ temps cles
t_pb = T("problem"); t_flotte = T("float"); t_sous = T("under"); t_reserv = T("tanks"); t_remplit = T("fill")
t_ballast = T("ballast"); t_lourd = T("Heavier"); t_descend = T("down"); t_remonte = T("come")
t_souffle = T("blow"); t_air = T("air"); t_chasse = T("pushed"); t_monte = T("rise")
t_plonge = T("dive"); t_pression = T("pressure"); t_ecrase = T("crushes"); t_canette = T("can")
t_coque = T("build", 2); t_epais = T("thick"); t_rond = T("round"); t_tube = T("tube"); t_forme = T("shape")
t_aveugle = T("underwater"); t_peri = T("periscope"); t_vagues = T("waves")
t_profond = T("Deeper", 2); t_noir = T("pitch"); t_son = T("sound"); t_echo = T("echoes"); t_sonar = T("sonar")
t_heures = T("after"); t_manque = T("runs"); t_split = T("split"); t_hydro = T("hydrogen"); t_respire = T("breathe")
t_helice = T("propeller"); t_equip = T("crew"); t_mois = T("months"); t_bravo = T("Congratulations")

# ------------------------------------------------------------------ materiaux
def mat_alpha(nom, rgb, rough=0.35, metal=0.0):
    m = mat(nom, rgb, rough, metal=metal)
    return m, m.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
coque_sm, alpha_sm = mat_alpha("CoqueSM", (0.06, 0.07, 0.08), 0.4, 0.6)
M = dict(
    eau=mat_eau("Eau", (0.0, 0.42, 0.75), 0.2), quai=mat("Quai", (0.55, 0.5, 0.45), 0.85),
    sable=mat("Sable", (0.6, 0.55, 0.42), 0.9), roche=mat_pierre("Pierre", (0.45, 0.42, 0.38)),
    fer=mat("FerProto", (0.35, 0.2, 0.12), 0.55, metal=0.6), laiton=mat("Laiton", (0.85, 0.6, 0.22), 0.25, metal=1.0),
    verre=mat("VerreRes", (0.8, 0.9, 1.0), 0.05, alpha=0.25), eau_res=mat("EauRes", (0.05, 0.35, 0.85), 0.1),
    bulle=mat("Bulle", (0.85, 0.95, 1.0), 0.05, alpha=0.6), fleche=mat_emission("Pression", (0.3, 0.75, 1.0), 4.0),
    sonar=mat_emission("Sonar", (0.2, 1.0, 0.8), 6.0), phare=mat_emission("PhareSM", (1.0, 0.95, 0.8), 0.0),
    rouge=mat("Rouge", (0.7, 0.05, 0.04), 0.4), planche=mat("Planche", (0.5, 0.3, 0.14), 0.7),
    blanc=mat("Blanc", (0.9, 0.9, 0.88), 0.4), machine=mat("Machine", (0.55, 0.6, 0.62), 0.3, metal=0.8),
    h2=mat("BulleH2", (1.0, 1.0, 1.0), 0.1, alpha=0.7), o2=mat("BulleO2", (0.4, 0.7, 1.0), 0.1, alpha=0.7),
    fantome=mat_emission("Fantome", (0.1, 0.75, 1.0), 4.0), lumint=mat_emission("LumInt", (1.0, 0.85, 0.6), 3.0),
)

if REAL:
    realiste.HDRI = "kloofendal_38d_partly_cloudy_puresky"
ciel_vif(1.0, nuages=False)
sol = soleil(4.5, (50, -10, 30))
cam, cvise = camera(30)

# ------------------------------------------------------------------ decor : cote rocheuse, jetee, pleine mer
D = 18.0
NIV = -0.9
boite("Eau", -400, 600, -400, 400, -0.95, NIV, M["eau"]); bpy.data.objects["Eau"].visible_shadow = False   # surface (vue de dessus et de dessous)
boite("Fond", -400, 600, -400, 400, -61, -60, M["sable"])
# jetee en beton derriere le prototype
MJ = dict(beton=mat("BetonJetee", (0.6, 0.58, 0.54), 0.85), noir=mat("BittePeinte", (0.05, 0.05, 0.05), 0.5),
          blanc=mat("PhareBlanc", (0.92, 0.92, 0.9), 0.5), rouge=mat("PhareRouge", (0.75, 0.08, 0.05), 0.5),
          lampe=mat_emission("LampePhare", (1.0, 0.9, 0.6), 8.0), falaise=mat("Falaise", (0.4, 0.38, 0.33), 0.9))
boite("BetonJetee", -60, 30, 4.0, 11.0, -8.0, 0.6, MJ["beton"])
for x in range(-55, 30, 8):
    cylindre("Bitte", (x, 4.6, 0.85), 0.22, 0.5, MJ["noir"], 12)
# phare au bout de la jetee
cylindre("Phare", (26, 7.5, 6.6), 1.6, 12.0, MJ["blanc"], 32, r_haut=1.2)
for z in (3.0, 7.0, 11.0):
    cylindre("PhareBande", (26, 7.5, z), 1.62 - 0.035 * z, 1.4, MJ["rouge"], 32)
cylindre("Lanterne", (26, 7.5, 13.3), 1.0, 1.4, MJ["lampe"], 24)
cylindre("Toit", (26, 7.5, 14.4), 1.3, 0.8, MJ["rouge"], 24, r_haut=0.1)
# falaises au loin
random.seed(11)
for k in range(26):
    x = -260 + k * 28 + random.uniform(-8, 8); r = random.uniform(22, 40)
    o = sphere("Falaise", (x, random.uniform(150, 190), random.uniform(-14, 0)), r, MJ["falaise"], 4)
    o.scale = (random.uniform(1.0, 1.5), random.uniform(0.6, 0.9), random.uniform(1.0, 1.6))
    dm = o.modifiers.new("d", "DISPLACE"); tx = bpy.data.textures.new("fx", "VORONOI"); tx.noise_scale = 9.0; dm.texture = tx; dm.strength = 7.0; dm.texture_coords = "LOCAL"
# bouees
for (x, y) in ((-25, -30), (60, -40), (110, 20)):
    sphere("Bouee", (x, y, NIV + 0.3), 0.7, MJ["rouge"], 3)
random.seed(5)
for k in range(30):          # rochers au fond
    r = random.uniform(1.0, 4.0)
    o = sphere("Rocher", (random.uniform(-20, 140), random.uniform(-15, 15), -60 + r * 0.3), r, M["roche"], 3)
    o.scale = (random.uniform(0.8, 1.6), random.uniform(0.7, 1.3), random.uniform(0.5, 0.9))
    dm = o.modifiers.new("d", "DISPLACE"); tx = bpy.data.textures.new("rx", "CLOUDS"); tx.noise_scale = 0.8; dm.texture = tx; dm.strength = 0.5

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
def bulles(t0, centre, n=12, h=4.0, dur=1.6, taille=0.08, m=None, etal=0.4):
    for _ in range(n):
        b = sphere("Bulle", (0, 0, 0), taille * random.uniform(0.6, 1.5), m or M["bulle"], 2)
        ts = t0 + random.uniform(0, dur * 0.6)
        c = Vector(centre) + Vector((random.uniform(-etal, etal), random.uniform(-etal, etal), 0))
        cle(b, "location", ts, tuple(c)); cle(b, "location", ts + dur, tuple(c + Vector((random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), h))))
        cle(b, "scale", 0, (0, 0, 0)); cle(b, "scale", ts - 0.01, (0, 0, 0)); cle(b, "scale", ts + 0.1, (1, 1, 1))
        cle(b, "scale", ts + dur - 0.1, (1.4, 1.4, 1.4)); cle(b, "scale", ts + dur, (0, 0, 0))

# ------------------------------------------------------------------ le prototype (coque en fer + 2 ballasts transparents)
PR = vide("Proto", (0, -6, NIV + 0.35))
cylindre("CoqueP", (0, 0, 0), 0.9, 5.0, M["fer"], 32, axe="X", parent=PR)
for x in (-2.5, 2.5):
    sphere("BoutP", (x, 0, 0), 0.9, M["fer"], 3, parent=PR).scale = (0.6, 1, 1)
cylindre("TourP", (0.4, 0, 1.0), 0.45, 0.9, M["fer"], 24, parent=PR)
cylindre("HublotP", (0.4, -0.46, 1.1), 0.14, 0.05, M["laiton"], 16, axe="Y", parent=PR)
RES = []
for y in (-0.75, 0.75):
    g = vide("Ballast", (0, y, -0.85), PR)
    cylindre("Verre", (0, 0, 0), 0.42, 4.0, M["verre"], 24, axe="X", parent=g)
    w = boite("EauB", -1.95, 1.95, -0.36, 0.36, -0.4, 0.4, M["eau_res"], parent=g)
    w.scale = (1, 1, 0.0); w.location.z = -0.38
    RES.append(w)
fleches = []
for k in range(10):
    a = R(36 * k)
    g = vide("Fleche", (0, 0, 0), PR)
    c = cylindre("FlecheC", (0, 0, 0), 0.25, 0.6, M["fleche"], 12, r_haut=0.0, parent=g)
    g["a"] = a; fleches.append(g)

# ------------------------------------------------------------------ le vrai sous-marin
SM = vide("SousMarin", (40, 0, -12))
L_SM, R_SM = 12.0, 1.4
ANNEAUX = []
for k in range(12):
    x = -L_SM / 2 + 0.5 + k
    a = cylindre("Anneau", (x, 0, 0), R_SM, 1.0, coque_sm, 40, axe="X", parent=SM)
    ANNEAUX.append(a)
proue = sphere("Proue", (L_SM / 2, 0, 0), R_SM, coque_sm, 4, parent=SM); proue.scale = (1.3, 1, 1)
poupe = cylindre("Poupe", (-L_SM / 2 - 1.6, 0, 0), 0.25, 3.2, coque_sm, 40, axe="X", parent=SM, r_haut=R_SM)
kiosque = vide("Kiosque", (2.0, 0, R_SM - 0.2), SM)
boite("Sail", -1.3, 1.3, -0.4, 0.4, 0, 2.2, coque_sm, parent=kiosque)
sphere("SailNez", (1.3, 0, 1.1), 0.4, coque_sm, 3, parent=kiosque).scale = (1.2, 1, 2.75)
boite("BarreK", -0.3, 0.3, -1.5, 1.5, 1.4, 1.5, coque_sm, parent=kiosque)
peri = vide("Periscope", (0.5, 0, 1.6), kiosque)
cylindre("Tube", (0, 0, 0.9), 0.09, 1.8, M["machine"], 12, parent=peri)
boite("Tete", -0.1, 0.25, -0.12, 0.12, 1.8, 2.05, M["machine"], parent=peri)
cylindre("Lentille", (0.26, 0, 1.92), 0.07, 0.03, M["laiton"], 12, axe="X", parent=peri)
gouvs = [boite("GouvH", -L_SM / 2 - 2.6, -L_SM / 2 - 1.6, -1.6, 1.6, -0.05, 0.05, coque_sm, parent=SM),
         boite("GouvV", -L_SM / 2 - 2.6, -L_SM / 2 - 1.6, -0.05, 0.05, -1.4, 1.4, coque_sm, parent=SM)]
helice = vide("Helice", (-L_SM / 2 - 3.25, 0, 0), SM)
for k in range(7):
    pl = boite("PaleSM", -0.04, 0.04, -0.12, 0.12, 0.1, 0.85, M["laiton"], parent=helice)
    pl.rotation_euler = (R(360 / 7 * k), R(25), 0)
cylindre("Moyeu", (0, 0, 0), 0.15, 0.4, M["laiton"], 16, axe="X", parent=helice)
phares = []
for y in (-0.6, 0.6):
    sphere("Phare", (L_SM / 2 + 1.5, y, -0.5), 0.15, M["phare"], 2, parent=SM)
    sp = bpy.data.lights.new("SpotSM", "SPOT"); sp.energy = 0; sp.spot_size = R(40); sp.color = (1, 0.95, 0.85)
    so = bpy.data.objects.new("SpotSM", sp); col().objects.link(so); so.parent = SM
    so.location = (L_SM / 2 + 1.6, y, -0.5); so.rotation_euler = (0, R(-80), 0)
    phares.append(sp)
# interieur (vu en coupe)
INT = vide("Interieur", (0, 0, 0), SM)
boite("Plancher", -5.5, 5.5, -1.1, 1.1, -0.8, -0.7, M["planche"], parent=INT)
mach = vide("Electrolyse", (-2.5, 0.3, -0.7), INT)
boite("Cuve", -0.5, 0.5, -0.35, 0.35, 0, 0.9, M["verre"], parent=mach)
boite("EauCuve", -0.46, 0.46, -0.31, 0.31, 0.02, 0.7, M["eau_res"], parent=mach)
for x, m_ in ((-0.25, M["machine"]), (0.25, M["machine"])):
    cylindre("Electrode", (x, 0, 0.6), 0.04, 0.9, m_, 8, parent=mach)
cylindre("TuyauO2", (0.25, 0, 1.25), 0.05, 0.6, M["o2"], 8, parent=mach)
# amenagement : couchettes, pupitre, periscope, tuyaux, vannes, casiers
MI = dict(gris=mat("GrisInt", (0.45, 0.5, 0.48), 0.5, metal=0.5), ecran=mat_emission("EcranVert", (0.2, 1.0, 0.4), 3.0),
          rouge=mat("VanneRouge", (0.8, 0.08, 0.05), 0.4), drap=mat("Drap", (0.75, 0.75, 0.68), 0.9),
          cuivre=mat("Cuivre", (0.8, 0.45, 0.25), 0.3, metal=1.0), orange=mat("Voyant", (1.0, 0.5, 0.1), 0.3))
for z in (-0.45, 0.15, 0.75):
    boite("Couchette", -5.6, -4.6, 0.25, 0.95, z, z + 0.08, MI["gris"], parent=INT)
    boite("Matelas", -5.55, -4.65, 0.3, 0.9, z + 0.08, z + 0.2, MI["drap"], parent=INT)
boite("Pupitre", 3.7, 5.3, 0.6, 1.0, -0.7, 0.3, MI["gris"], parent=INT)
for x in (3.9, 4.5, 5.1):
    boite("Ecran", x - 0.25, x + 0.25, 0.55, 0.6, 0.45, 0.85, MI["ecran"], parent=INT)
    for dx in (-0.12, 0.0, 0.12):
        sphere("Voyant", (x + dx, 0.58, 0.25), 0.03, MI["orange"], 1, parent=INT)
cylindre("PeriscopeInt", (1.1, 0.0, 0.35), 0.11, 2.1, MI["gris"], 16, parent=INT)
boite("Poignees", 0.9, 1.3, -0.06, 0.06, 0.2, 0.3, MI["gris"], parent=INT)
for y in (-0.75, 0.75):
    for zz in (0.95, 1.1):
        cylindre("Tuyau", (0, y * (1.1 - zz * 0.3), zz), 0.05, 10.5, MI["cuivre"], 10, axe="X", parent=INT)
for x in (-1.8, 0.0, 2.8):
    cylindre("Vanne", (x, 0.88, 0.4), 0.16, 0.04, MI["rouge"], 16, axe="Y", parent=INT)
for x in (-0.6, -0.1):
    boite("Casier", x - 0.22, x + 0.22, 0.7, 1.0, -0.7, 0.6, MI["gris"], parent=INT)
boite("Table", 2.6, 3.4, -0.2, 0.3, -0.05, 0.0, M["planche"], parent=INT)
for x in (-4.0, -1.0, 2.0, 4.5):
    sphere("Plafonnier", (x, 0, 1.2), 0.08, M["lumint"], 2, parent=INT)
lamp_int = bpy.data.lights.new("LumIntSM", "POINT"); lamp_int.energy = 0; lamp_int.color = (1, 0.85, 0.6)
li = bpy.data.objects.new("LumIntSM", lamp_int); col().objects.link(li); li.parent = SM; li.location = (0, -0.3, 0.9)
for xx in (-3.8, 3.8):
    lj = bpy.data.objects.new("LumIntSM2", lamp_int); col().objects.link(lj); lj.parent = SM; lj.location = (xx, -0.3, 0.9)
import humain as HU
equipe = []
for k, (x, y, rz) in enumerate(((-1.0, -0.2, R(180)), (0.3, 0.35, R(200)), (2.0, -0.25, R(160)),
                                 (4.3, 0.1, R(90)), (-4.0, -0.2, R(200)), (-3.0, 0.45, R(-90)))):
    h = HU.charger(f"Marin{k}")
    h.racine.parent = SM; h.racine.location = (x, y, -0.7); h.racine.rotation_euler = (0, 0, rz)
    h.poser(HU.POSES["debout"]); h.cle(1)
    equipe.append(h)
# ondes de pression sur la coque ronde
fleches2 = []
for k in range(12):
    g = vide("Fleche2", (0, 0, 0), SM)
    cylindre("FlecheC2", (0, 0, 0), 0.3, 0.7, M["fleche"], 12, r_haut=0.0, parent=g)
    g["a"] = R(30 * k); fleches2.append(g)
# sonar : anneaux qui partent et qui reviennent
ROC = Vector((92, 18, -56))
rocher_s = sphere("RocherSonar", tuple(ROC), 6.0, M["roche"], 3); rocher_s.scale = (1.5, 1.2, 1.6)
anneaux_s = []
M_ONDE = bpy.data.materials.new("OndeSonarMat"); M_ONDE.use_nodes = True
_nt = M_ONDE.node_tree; _nt.nodes.clear()
_o = _nt.nodes.new("ShaderNodeOutputMaterial"); _mx = _nt.nodes.new("ShaderNodeMixShader")
_tr = _nt.nodes.new("ShaderNodeBsdfTransparent"); _em = _nt.nodes.new("ShaderNodeEmission")
_em.inputs[0].default_value = (0.2, 1.0, 0.8, 1); _em.inputs[1].default_value = 5.0
_lw = _nt.nodes.new("ShaderNodeLayerWeight"); _lw.inputs[0].default_value = 0.15
_pw = _nt.nodes.new("ShaderNodeMath"); _pw.operation = "POWER"; _pw.inputs[1].default_value = 2.0
_nt.links.new(_lw.outputs["Facing"], _pw.inputs[0]); _nt.links.new(_pw.outputs[0], _mx.inputs[0])
_nt.links.new(_tr.outputs[0], _mx.inputs[1]); _nt.links.new(_em.outputs[0], _mx.inputs[2]); _nt.links.new(_mx.outputs[0], _o.inputs[0])
for k in range(3):
    o = bpy.data.objects.new("OndeSonar", bpy.data.meshes.new("Onde"))
    col().objects.link(o)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0); bm.to_mesh(o.data); bm.free()
    o.data.materials.append(M_ONDE)
    anneaux_s.append(o)

# ------------------------------------------------------------------ fantome du resultat (accroche)
bpy.context.view_layer.update()
fant_root = vide("FantomeRacine", (0, -6, 2.0))
for o in ANNEAUX + [proue, poupe] + list(kiosque.children) + gouvs:
    if o.type != "MESH":
        continue
    g = o.copy(); g.data = o.data.copy(); g.data.materials.clear(); g.data.materials.append(M["fantome"])
    col().objects.link(g); g.parent = None
    g.matrix_world = SM.matrix_world.inverted() @ o.matrix_world
    g.parent = fant_root
    for md in list(g.modifiers):
        g.modifiers.remove(md)
    w = g.modifiers.new("fil", "WIREFRAME"); w.thickness = 0.04
    g.animation_data_clear()
fant_root.scale = (0.6, 0.6, 0.6)
cle(fant_root, "rotation_euler", 0, (0, 0, R(-25)))
cle(fant_root, "rotation_euler", t_pb, (0, 0, R(35)))
cle(fant_root, "scale", 0, (0.6, 0.6, 0.6)); cle(fant_root, "scale", t_pb - 0.35, (0.6, 0.6, 0.6))
cle(fant_root, "scale", t_pb + 0.05, (0, 0, 0), "BACK", "EASE_IN")
visible(fant_root, 0, t_pb + 0.1)

# ------------------------------------------------------------------ animation
# un bateau qui flotte -> le prototype
bateau = vide("Barque", (0, -6, NIV + 0.1))
coqueb = cylindre("Barque", (0, 0, 0), 0.9, 4.5, M["planche"], 24, axe="X", parent=bateau); coqueb.scale = (1, 1, 0.45)
visible(bateau, t_pb - 0.1, t_reserv - 0.2)
visible(PR, t_reserv - 0.2, t_coque + 0.2)
apparait(PR, t_reserv - 0.2, 0.4)
for w in RES:
    cle(w, "scale", t_remplit - 0.1, (1, 1, 0.0)); cle(w, "scale", t_lourd - 0.1, (1, 1, 1.0))
    cle(w, "location", t_remplit - 0.1, (0, 0, -0.38)); cle(w, "location", t_lourd - 0.1, (0, 0, 0.0))
    cle(w, "scale", t_chasse - 0.2, (1, 1, 1.0)); cle(w, "scale", t_monte + 0.1, (1, 1, 0.05))
    cle(w, "location", t_chasse - 0.2, (0, 0, 0.0)); cle(w, "location", t_monte + 0.1, (0, 0, -0.36))
    cle(w, "scale", t_plonge - 0.3, (1, 1, 0.05)); cle(w, "scale", t_plonge + 0.3, (1, 1, 1.0))
    cle(w, "location", t_plonge - 0.3, (0, 0, -0.36)); cle(w, "location", t_plonge + 0.3, (0, 0, 0.0))
def z_proto(t):
    z0 = NIV + 0.35
    if t < t_lourd:
        return z0
    if t < t_souffle:
        return z0 - 6.0 * lisse01((t - t_lourd) / 1.4)
    if t < t_chasse:
        return z0 - 6.0
    if t < t_plonge:
        return z0 - 6.0 + 6.0 * lisse01((t - t_chasse) / 1.2)
    return z0 - 16.0 * lisse01((t - t_plonge) / 1.5)
def lisse01(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
for k in range(int((t_coque - t_reserv) * 4)):
    t = t_reserv + k * 0.25
    cle(PR, "location", t, (0.15 * t, -6, z_proto(t)))
# bulles d'air comprime
for w_, y in zip(RES, (-0.75, 0.75)):
    bulles(t_air, (0.3 * t_air, -6 + y, NIV + 0.35 - 6.0 - 0.9), 25, 6.5, 2.2, 0.09, etal=1.8)
# pression : fleches qui se referment, la coque s'ecrase
for g in fleches:
    a = g["a"]
    d_out = Vector((0, math.cos(a), math.sin(a)))
    cle(g, "location", 0, tuple(d_out * 2.6)); cle(g, "location", t_pression - 0.1, tuple(d_out * 2.6))
    cle(g, "location", t_ecrase + 0.3, tuple(d_out * 1.15))
    g.rotation_euler = (a + R(90) + R(180), 0, 0)
    cle(g, "scale", 0, (0, 0, 0)); cle(g, "scale", t_pression - 0.1, (0, 0, 0)); cle(g, "scale", t_pression + 0.15, (1, 1, 1))
    cle(g, "scale", t_canette, (1, 1, 1)); cle(g, "scale", t_canette + 0.2, (0, 0, 0))
crush = [c for c in PR.children if c.name.startswith(("CoqueP", "BoutP"))]
for c in crush:
    sc = tuple(c.scale)
    cle(c, "scale", t_ecrase - 0.05, sc)
    cle(c, "scale", t_ecrase + 0.35, (sc[0], sc[1] * 0.55, sc[2] * 0.75), "ELASTIC", "EASE_OUT")
# le vrai sous-marin : anneaux d'acier un par un
visible(SM, t_coque - 0.1)
ta, tb = t_coque, t_tube - 0.2
for k, a in enumerate(ANNEAUX):
    apparait(a, ta + (tb - ta) * k / (len(ANNEAUX) - 1), 0.25)
apparait(proue, tb, 0.3); apparait(poupe, tb + 0.05, 0.3)
apparait(kiosque, t_tube, 0.35)
for g in gouvs:
    apparait(g, t_tube + 0.1, 0.3)
for g in fleches2:
    a = g["a"]; d_out = Vector((0, math.cos(a), math.sin(a)))
    g.rotation_euler = (a + R(90) + R(180), 0, 0)
    g.location = (random.uniform(-4, 4), 0, 0)
    base = Vector(g.location)
    cle(g, "location", t_forme - 0.3, tuple(base + d_out * 3.0)); cle(g, "location", t_forme + 0.15, tuple(base + d_out * 1.75))
    cle(g, "location", t_forme + 0.6, tuple(base + d_out * 3.2), "BACK", "EASE_OUT")
    cle(g, "scale", 0, (0, 0, 0)); cle(g, "scale", t_forme - 0.31, (0, 0, 0)); cle(g, "scale", t_forme - 0.15, (1, 1, 1))
    cle(g, "scale", t_aveugle - 0.3, (1, 1, 1)); cle(g, "scale", t_aveugle - 0.1, (0, 0, 0))
# periscope
cle(peri, "location", 0, (0.5, 0, 0.3)); cle(peri, "location", t_peri - 0.1, (0.5, 0, 0.3))
cle(peri, "location", t_peri + 0.6, (0.5, 0, 2.9), "QUAD", "EASE_OUT")
cle(peri, "location", t_profond - 0.1, (0.5, 0, 2.9)); cle(peri, "location", t_profond + 0.4, (0.5, 0, 0.3))
cle(peri, "rotation_euler", t_peri + 0.6, (0, 0, 0)); cle(peri, "rotation_euler", t_vagues + 0.2, (0, 0, R(-70)))
# trajectoire du sous-marin
def pos_sm(t):
    if t < t_aveugle - 0.3:
        return Vector((40 + 0.2 * (t - t_coque), 0, -12))
    if t < t_profond:
        u = lisse01((t - t_aveugle + 0.3) / 1.3)
        return Vector((40 + 0.2 * (t - t_coque), 0, -12 + 6.6 * u))
    if t < t_heures - 0.3:
        u = lisse01((t - t_profond) / 2.2)
        x = 40 + 0.2 * (t - t_coque) + 30 * u
        return Vector((x, 0, -5.4 - 45 * u))
    x0 = 40 + 0.2 * (t_heures - 0.3 - t_coque) + 30
    return Vector((x0 + 0.5 * (t - t_heures + 0.3) + (1.8 * (t - t_helice) if t > t_helice else 0), 0, -50.4))
for k in range(int(DUREE * 4) + 1):
    t = k * 0.25
    if t >= t_coque - 0.2:
        cle(SM, "location", t, tuple(pos_sm(t)))
        cle(SM, "rotation_euler", t, (0, R(12) * math.sin(math.pi * min(1, max(0, (t - t_profond) / 2.2))) if t_profond <= t <= t_profond + 2.2 else 0, 0))
# sonar
P_SON = None
for k, o in enumerate(anneaux_s):
    t0 = t_son + 0.35 * k
    p0 = pos_sm(t0) + Vector((L_SM / 2 + 1.5, 0, 0))
    cle(o, "location", t0, tuple(p0)); cle(o, "location", t_echo + 0.5, tuple(p0))
    cle(o, "scale", 0, (0, 0, 0)); cle(o, "scale", t0 - 0.01, (0, 0, 0)); cle(o, "scale", t0 + 0.05, (0.5, 0.5, 0.5))
    cle(o, "scale", t0 + 1.0, (20, 20, 20)); cle(o, "scale", t0 + 1.05, (0, 0, 0))
    # echo : petite onde qui revient du rocher
    e = o.copy(); e.data = o.data; col().objects.link(e)
    te = t0 + 1.0
    cle(e, "location", te, tuple(ROC)); cle(e, "scale", 0, (0, 0, 0)); cle(e, "scale", te - 0.01, (0, 0, 0))
    cle(e, "scale", te + 0.05, (1, 1, 1)); cle(e, "scale", te + 0.9, (12, 12, 12)); cle(e, "scale", te + 0.95, (0, 0, 0))
# phares et lumieres (profondeur)
for sp in phares:
    sp.keyframe_insert("energy", frame=f(t_noir)); sp.energy = 4000; sp.keyframe_insert("energy", frame=f(t_noir + 0.4))
n_ph = M["phare"].node_tree.nodes["Emission"].inputs[1]
n_ph.keyframe_insert("default_value", frame=f(t_noir)); n_ph.default_value = 30; n_ph.keyframe_insert("default_value", frame=f(t_noir + 0.4))
# coupe : la coque devient transparente, on voit l'equipage et l'electrolyse
alpha_sm.default_value = 1.0; alpha_sm.keyframe_insert("default_value", frame=f(t_heures - 0.2))
alpha_sm.default_value = 0.1; alpha_sm.keyframe_insert("default_value", frame=f(t_heures + 0.3))
alpha_sm.keyframe_insert("default_value", frame=f(t_helice - 0.3))
alpha_sm.default_value = 1.0; alpha_sm.keyframe_insert("default_value", frame=f(t_helice + 0.1))
alpha_sm.keyframe_insert("default_value", frame=f(t_equip - 0.1))
alpha_sm.default_value = 0.1; alpha_sm.keyframe_insert("default_value", frame=f(t_equip + 0.2))
alpha_sm.keyframe_insert("default_value", frame=f(t_mois + 0.2))
alpha_sm.default_value = 1.0; alpha_sm.keyframe_insert("default_value", frame=f(t_mois + 0.5))
lamp_int.keyframe_insert("energy", frame=f(t_heures - 0.2)); lamp_int.energy = 450; lamp_int.keyframe_insert("energy", frame=f(t_heures + 0.2))
lh = bpy.data.lights.new("LumHelice", "POINT"); lh.color = (0.75, 0.9, 1.0); lh.shadow_soft_size = 1.5
loh = bpy.data.objects.new("LumHelice", lh); col().objects.link(loh); loh.parent = SM; loh.location = (-L_SM / 2 - 1.0, -4.0, 2.0)
lh.energy = 0; lh.keyframe_insert("energy", frame=f(t_noir)); lh.energy = 2500; lh.keyframe_insert("energy", frame=f(t_noir + 0.4))
def revisible(ob, t_on):
    for o in [ob] + list(ob.children_recursive):
        for fc in _fcurves(o):
            if fc.data_path == "hide_render":
                fc.keyframe_points.clear()
    visible(ob, t_on)
revisible(INT, t_heures - 0.3)
for h in equipe:
    revisible(h.racine, t_heures - 0.3)
apparait(mach, t_split - 0.2, 0.35)
for k in range(5):
    t0 = t_hydro - 0.3 + 0.3 * k
    p = pos_sm(t0) + Vector((-2.75, 0.3, -0.7 + 0.2))
    bulles(t0, p, 6, 0.55, 0.8, 0.035, M["h2"], etal=0.05)
    bulles(t0, p + Vector((0.5, 0, 0)), 4, 0.55, 0.8, 0.045, M["o2"], etal=0.05)
# l'equipage : manque d'air (penche), puis respire
for h in equipe:
    for t, pose in ((t_manque - 0.2, HU.POSES["debout"]), (t_manque + 0.2, {**HU.POSES["debout"], "Head": (0.3, 0, -0.6), "Spine2": (0.25, 0, 1)}),
                    (t_respire - 0.1, {**HU.POSES["debout"], "Head": (0.3, 0, -0.6), "Spine2": (0.25, 0, 1)}),
                    (t_respire + 0.3, {**HU.POSES["debout"], "Head": (0, 0, 1), "LeftArm": (0.1, 0.5, 0.6), "RightArm": (0.1, -0.5, 0.6)}),
                    (t_respire + 1.0, HU.POSES["debout"])):
        h.poser(pose); h.cle(f(t))
# helice
cle(helice, "rotation_euler", t_helice - 0.1, (0, 0, 0))
cle(helice, "rotation_euler", DUREE, (R(360 * 2.5 * (DUREE - t_helice)), 0, 0))
for fc in _fcurves(helice):
    for k in fc.keyframe_points:
        k.interpolation = "LINEAR"
for k in range(14):
    t0 = t_helice + 0.3 * k
    bulles(t0, pos_sm(t0) + Vector((-L_SM / 2 - 3.6, 0, 0)), 3, 1.5, 1.2, 0.07, etal=0.6)

# lumiere : sous l'eau plus sombre, au fond presque noir
bg = bpy.context.scene.world.node_tree.nodes["Background"].inputs[1]; b0 = bg.default_value
sun = sol.data; s0 = sun.energy
def cle_lum(t, fb, fs):
    bg.default_value = b0 * fb; bg.keyframe_insert("default_value", frame=f(t))
    sun.energy = s0 * fs; sun.keyframe_insert("energy", frame=f(t))
cle_lum(0, 1, 1); cle_lum(t_profond, 1, 1); cle_lum(t_noir + 0.3, 0.02, 0.03)
cle_lum(t_bravo - 0.2, 0.02, 0.03); cle_lum(t_bravo + 0.6, 0.15, 0.3)

# ------------------------------------------------------------------ camera
SOUS_L_EAU = []   # (t0, t1, densite)
def cam_at(t):
    if t < t_pb:
        a = R(-70) + 0.16 * t; c = Vector((0, -6, 2.0))
        return c + Vector((10 * math.cos(a), 10 * math.sin(a), 2.0)), c, 30, 0.0
    if t < t_reserv - 0.2:
        return Vector((4.5, -16.0, 0.6)), Vector((0, -6, NIV + 0.3)), 28, 0.0
    if t < t_lourd:
        return Vector((6.0, -20.0, NIV + 1.4)), Vector((0, -6, NIV - 0.2)), 26, 0.0
    zp = z_proto(t); xp = 0.15 * t
    if t < t_plonge:
        return Vector((xp + 5.0, -18.0, max(NIV - 1.2, min(zp + 0.6, NIV + 1.0)) if t < t_lourd + 0.6 else zp + 0.4)), Vector((xp, -6, zp)), 26, 0.0 if t < t_lourd + 0.6 else 1.0
    if t < t_coque - 0.2:
        return Vector((xp + 5.0, -17.0, zp + 1.2)), Vector((xp, -6, zp)), 26, 1.0
    p = pos_sm(t)
    if t < t_aveugle - 0.3:
        u = (t - t_coque) / (t_aveugle - t_coque)
        return p + Vector((7 - 1 * u, -18, 2.2)), p + Vector((-2.0, 0, 0.3)), 24, 1.0
    if t < t_peri - 0.2:
        return p + Vector((11, -22, 2.0)), p + Vector((-0.5, 0, 0.6)), 24, 1.0
    if t < t_profond:
        k = Vector((p.x + 2.5, 0, 0))
        return Vector((p.x + 7.0, -7.0, NIV + 1.0)), Vector((p.x + 2.5, 0, NIV + 1.0)), 32, 0.0
    if t < t_heures - 0.3:
        return p + Vector((13, -24, 4.0)), p + Vector((3, 0, -1.0)), 24, 2.5 if t > t_noir else 1.5
    if t < t_helice - 0.3:
        return p + Vector((-6.8, -4.6, 1.4)), p + Vector((-1.6, 0, 0.1)), 20, 2.0
    if t < t_equip - 0.1:
        return p + Vector((-15.0, -8.0, 1.0)), p + Vector((-L_SM / 2 - 2.0, 0, 0)), 28, 2.0
    if t < t_bravo - 0.2:
        return p + Vector((6.5, -4.6, 1.4)), p + Vector((0.8, 0, 0.1)), 20, 2.0
    u = (t - t_bravo + 0.2) / (DUREE - t_bravo + 0.2)
    return p + Vector((12 + 3 * u, -19 - 3 * u, 3 + 1.5 * u)), p + Vector((1, 0, 0)), 26, 1.5

# brouillard sous-marin (compositeur, passe Mist)
rendu(s, samples=12)
s.view_layers[0].use_pass_mist = True
s.world.mist_settings.start = 2.0; s.world.mist_settings.depth = 35.0; s.world.mist_settings.falloff = "QUADRATIC"
ng = s.compositing_node_group
rl = [n for n in ng.nodes if n.bl_idname == "CompositorNodeRLayers"][0]
gl = [n for n in ng.nodes if n.bl_idname == "CompositorNodeGlare"][0]
mx = ng.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
mv = ng.nodes.new("ShaderNodeValue"); mv.name = "brume"
mu = ng.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.use_clamp = True
ng.links.new(rl.outputs["Mist"], mu.inputs[0]); ng.links.new(mv.outputs[0], mu.inputs[1])
ng.links.new(mu.outputs[0], mx.inputs["Factor"])
ng.links.new(rl.outputs["Image"], mx.inputs[6])
cb = ng.nodes.new("ShaderNodeMix"); cb.data_type = "RGBA"; cb.name = "teinte"
cb.inputs[6].default_value = (0.02, 0.18, 0.28, 1); cb.inputs[7].default_value = (0.0, 0.01, 0.03, 1)
cbv = ng.nodes.new("ShaderNodeValue"); cbv.name = "noirceur"; ng.links.new(cbv.outputs[0], cb.inputs["Factor"])
ng.links.new(cb.outputs[2], mx.inputs[7])
# teinte bleutee de l'image entiere sous l'eau
tt = ng.nodes.new("ShaderNodeMix"); tt.data_type = "RGBA"; tt.blend_type = "MULTIPLY"
ttv = ng.nodes.new("ShaderNodeValue"); ttv.name = "bleu"
ng.links.new(ttv.outputs[0], tt.inputs["Factor"]); ng.links.new(mx.outputs[2], tt.inputs[6]); tt.inputs[7].default_value = (0.45, 0.8, 1.0, 1)
ng.links.new(tt.outputs[2], gl.inputs["Image"])

for fr in range(1, f(DUREE) + 1):
    t = (fr - 1) / FPS
    p, v, lens, brume = cam_at(t)
    cam.location = p; cam.keyframe_insert("location", frame=fr)
    cvise.location = v; cvise.keyframe_insert("location", frame=fr)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=fr)
    sous = 1.0 if p.z < NIV - 0.05 else 0.0
    mv.outputs[0].default_value = min(1.0, brume) * sous; mv.outputs[0].keyframe_insert("default_value", frame=fr)
    cbv.outputs[0].default_value = (1.0 if brume > 2.0 else 0.6 if brume > 1.4 else 0.0) * sous; cbv.outputs[0].keyframe_insert("default_value", frame=fr)
    ttv.outputs[0].default_value = sous; ttv.outputs[0].keyframe_insert("default_value", frame=fr)
for ob in (cam, cvise):
    constant(ob, "location")
s.render.use_motion_blur = False
lancer(s, os.path.join(ICI, "frames"))

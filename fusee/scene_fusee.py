"""Video 'How do you build a rocket to the Moon' : de la balle lancee a la capsule qui amerrit.
python scene_fusee.py [--test 1,5,9] [--range 1:1081] [--out DOSSIER]"""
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
s = init(DUREE, graine=21)
REAL = os.environ.get("REALISTE") == "1"

# ------------------------------------------------------------------ temps cles
t_pb = T("problem"); t_lance = T("Throw"); t_tombe = T("falls")
t_brule = T("burn"); t_gaz = T("gas"); t_decol = T("shoots"); t_panne = T("runs"); t_chute = T("falls", 2)
t_plus = T("more"); t_lourd = T("heavy"); t_idee = T("Then"); t_etages = T("stages")
t_empile = T("Stack"); t_largue = T("drop"); t_vide = T("empty"); t_leger = T("Lighter"); t_vite = T("faster")
t_haut = T("high"); t_air = T("air"); t_feu = T("fire"); t_oxy = T("oxygen"); t_porte = T("carries")
t_lox = T("liquid"); t_reservoir = T("tank"); t_espace = T("space"); t_retour = T("come")
t_rentree = T("Hitting"); t_rouge = T("red-hot"); t_bouclier = T("heat"); t_brule2 = T("burns")
t_para = T("parachutes"); t_plouf = T("splash"); t_bravo = T("Congratulations")

# ------------------------------------------------------------------ materiaux
def mat_alpha(nom, rgb, rough=0.35, metal=0.0):
    m = mat(nom, rgb, rough, metal=metal)
    b = m.node_tree.nodes["Principled BSDF"]
    return m, b.inputs["Alpha"]
coque3, alpha3 = mat_alpha("CoqueS3", (0.92, 0.92, 0.9), 0.35)
M = dict(
    blanc=mat("Blanc", (0.92, 0.92, 0.9), 0.35), noir=mat("NoirF", (0.02, 0.02, 0.025), 0.4),
    rouge=mat("Rouge", (0.75, 0.05, 0.03), 0.35), alu=mat("Alu", (0.7, 0.72, 0.75), 0.25, metal=1.0),
    tuyere=mat("Tuyere", (0.08, 0.08, 0.09), 0.3, metal=0.9), balle=mat("Balle", (0.9, 0.75, 0.1), 0.4),
    fumee=mat("Fumee", (0.75, 0.74, 0.72), 1.0), beton=mat("Beton", (0.5, 0.5, 0.5), 0.8),
    carbu=mat("Carbu", (1.0, 0.45, 0.05), 0.3), lox=mat("Lox", (0.15, 0.45, 1.0), 0.15),
    tuyau=mat("Tuyau", (0.8, 0.8, 0.82), 0.2, metal=1.0), bouclier=mat("Bouclier", (0.12, 0.08, 0.05), 0.85),
    para_o=mat("ParaOrange", (1.0, 0.35, 0.05), 0.7), para_b=mat("ParaBlanc", (0.95, 0.95, 0.95), 0.7),
    corde=mat("Corde", (0.85, 0.85, 0.8), 0.8), capsule=mat("Capsule", (0.78, 0.8, 0.83), 0.35, metal=0.5),
    lune=mat("Lune", (0.55, 0.55, 0.53), 0.95, bruit=0.6, echelle=14), etoile=mat_emission("Etoile", (1, 1, 1), 6.0),
    flamme=mat_emission("Flamme", (1.0, 0.55, 0.12), 30.0), coeur=mat_emission("Coeur", (1.0, 0.9, 0.6), 60.0),
    plasma=mat_emission("Plasma", (1.0, 0.35, 0.08), 0.0), vitesse=mat_emission("Vitesse", (0.9, 0.95, 1.0), 2.0),
    eclat=mat_emission("EclatChaleur", (1.0, 0.5, 0.1), 40.0), fantome=mat_emission("Fantome", (0.1, 0.75, 1.0), 4.0),
    mer=mat_eau("Mer", (0.0, 0.35, 0.7), 0.15), ecume=mat("Ecume", (0.95, 0.97, 1.0), 0.3),
)
# rouge incandescent de la capsule
def incandescent(m):
    N, L = m.node_tree.nodes, m.node_tree.links
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.25, 0.05, 1)
    v = N.new("ShaderNodeValue"); v.name = "chaud"; v.outputs[0].default_value = 0.0
    L.new(v.outputs[0], em.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); out = N["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    L.new(src, ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs["Surface"])
incandescent(M["capsule"]); incandescent(M["bouclier"])
# la Terre vue de l'espace
def mat_terre():
    m = bpy.data.materials.new("TerreEspace"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.6
    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 3.0; n1.inputs["Detail"].default_value = 10
    L.new(tc.outputs["Generated"], n1.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].position = 0.52; e[0].color = (0.01, 0.08, 0.3, 1); e[1].position = 0.56; e[1].color = (0.12, 0.35, 0.08, 1)
    e3 = cr.color_ramp.elements.new(0.66); e3.color = (0.45, 0.38, 0.2, 1)
    L.new(n1.outputs["Fac"], cr.inputs["Fac"])
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 9.0; n2.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Generated"], n2.inputs["Vector"])
    nu = N.new("ShaderNodeMapRange"); nu.inputs["From Min"].default_value = 0.6; nu.inputs["From Max"].default_value = 0.75
    L.new(n2.outputs["Fac"], nu.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    L.new(nu.outputs[0], mx.inputs["Factor"]); L.new(cr.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (1, 1, 1, 1)
    L.new(mx.outputs[2], b.inputs["Base Color"])
    # halo atmospherique
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.25
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.3, 0.6, 1.0, 1)
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 0.8
    L.new(lw.outputs["Facing"], mu.inputs[0]); L.new(mu.outputs[0], em.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); L.new(b.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1])
    L.new(ad.outputs[0], N["Material Output"].inputs["Surface"])
    return m
M["terre_esp"] = mat_terre()

if REAL:
    import realiste
    realiste.HDRI = "qwantani_noon_puresky"
    realiste.REMPLACE["Lande"] = lambda m: realiste._pbr(m, "aerial_grass_rock", 10.0, relief=0.5)
    realiste.REMPLACE["Dalle"] = lambda m: realiste._pbr(m, "concrete_floor_02", 4.0, relief=0.3)
    realiste.REMPLACE["Hangar"] = lambda m: realiste._pbr(m, "corrugated_iron_02", 4.0, (0.95, 0.95, 0.92), 0.7, relief=0.5, clair=2.2)
    realiste.REMPLACE["Citerne"] = lambda m: realiste._pbr(m, "metal_plate", 3.0, relief=0.3)
    realiste.REMPLACE["SableCote"] = lambda m: realiste._pbr(m, "coast_sand_01", 6.0, relief=0.4)
ciel_vif(1.0, nuages=False)
sol = soleil(4.5, (52, -10, -40))
cam, cvise = camera(30)

# ------------------------------------------------------------------ decor : base de lancement en bord de mer
PAD = Vector((3.0, 0.0, 0.0))
MD = dict(lande=mat("Lande", (0.32, 0.36, 0.18), 0.95), dalle=mat("Dalle", (0.62, 0.6, 0.56), 0.8),
          sable=mat("SableCote", (0.78, 0.7, 0.52), 0.9), tour=mat("TourRouge", (0.72, 0.12, 0.05), 0.5, metal=0.6),
          hangar=mat("Hangar", (0.88, 0.88, 0.86), 0.6), bleu=mat("HangarBleu", (0.1, 0.25, 0.6), 0.5),
          acier=mat("AcierBase", (0.6, 0.62, 0.64), 0.35, metal=0.9))
boite("Lande", -900, 900, -900, 120, -0.3, -0.02, MD["lande"])
boite("Dalle", PAD.x - 16, PAD.x + 16, -16, 16, -0.05, 0.0, MD["dalle"])
boite("Pas", PAD.x - 3.5, PAD.x + 3.5, -3.5, 3.5, 0.0, 0.25, M["beton"])
plage = boite("SableCote", -900, 900, 118, 175, -0.3, -0.04, MD["sable"])
boite("MerBase", -3000, 3000, 160, 4000, -0.6, -0.12, M["mer"])
# route de service
boite("Route", PAD.x - 3, PAD.x + 3, -900, -30, -0.04, 0.0, MD["dalle"])
# tour de lancement en treillis rouge, a cote du pas de tir
TX, TY = PAD.x - 9.0, 7.0
for dx in (-2, 2):
    for dy in (-2, 2):
        boite("TourMont", TX + dx - 0.18, TX + dx + 0.18, TY + dy - 0.18, TY + dy + 0.18, 0, 70, MD["tour"])
def barre(a, b, e=0.08):
    a, b = Vector(a), Vector(b); d = b - a
    o = cylindre("TourDiag", tuple((a + b) / 2), e, d.length, MD["tour"], 6)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
for k in range(0, 70, 3):
    for (x0, y0, x1, y1) in ((-2, -2, 2, -2), (-2, 2, 2, 2), (-2, -2, -2, 2), (2, -2, 2, 2)):
        barre((TX + x0, TY + y0, k), (TX + x1, TY + y1, k), 0.1)
        barre((TX + x0, TY + y0, k), (TX + x1, TY + y1, k + 3))
for z in (12, 30, 50):
    boite("BrasAcces", TX + 2, PAD.x - 2.4, TY - 0.5, TY + 0.5, z, z + 0.5, MD["acier"])
    for k in (-0.5, 0.5):
        boite("Garde", TX + 2, PAD.x - 2.4, TY + k - 0.03, TY + k + 0.03, z + 0.5, z + 1.5, MD["acier"])
cylindre("Paratonnerre", (TX, TY, 74), 0.12, 8, MD["acier"], 8)
# grand hangar d'assemblage et batiments au loin
boite("VAB", -190, -110, 140 - 60, 140, 0, 95, MD["hangar"])
boite("VABPorte", -165, -135, 79.5, 80, 0, 80, MD["bleu"])
boite("VAB2", -105, -80, 100, 135, 0, 30, MD["hangar"])
boite("Controle", 120, 160, -140, -110, 0, 12, MD["hangar"])
# sphere de carburant et reservoirs
for (x, y, r) in ((55, 45, 7), (-45, 50, 6)):
    sphere("Spherecarbu", (x, y, r + 3), r, MD["hangar"], 3)
    for a in range(6):
        aa = R(60 * a)
        cylindre("PiedSphere", (x + r * 0.7 * math.cos(aa), y + r * 0.7 * math.sin(aa), (r + 3) / 2), 0.25, r + 3, MD["acier"], 8)
for k, x in enumerate((70, 82)):
    cylindre("Citerne", (x, -40, 6), 4, 12, MD["hangar"], 32)
# poteaux d'eclairage autour du pas
for (x, y) in ((PAD.x - 26, -26), (PAD.x + 26, -26), (PAD.x - 26, 26), (PAD.x + 26, 26)):
    cylindre("Mat", (x, y, 9), 0.2, 18, MD["acier"], 8)
    boite("Projo", x - 1, x + 1, y - 0.3, y + 0.3, 17.6, 18.6, MD["acier"])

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
def cone(nom, loc, r0, r1, h, m, parent=None, n=32):
    return cylindre(nom, loc, r0, h, m, n, parent=parent, r_haut=r1)
def flamme(nom, parent, z, r, L):
    """Flamme pointant vers le bas sous la tuyere (origine au haut de la flamme)."""
    g = vide(nom, (0, 0, z), parent)
    o = cone(nom + "Ext", (0, 0, -L / 2), r * 0.15, r, L, M["flamme"], g, 20)
    c = cone(nom + "Int", (0, 0, -L * 0.3), r * 0.05, r * 0.6, L * 0.6, M["coeur"], g, 16)
    return g
def petite_fusee(nom, r=0.15, h=1.2, couleur=None):
    g = vide(nom)
    cylindre("Corps", (0, 0, 0.2 + h / 2), r, h, M["blanc"], 24, parent=g)
    cylindre("Bande", (0, 0, 0.2 + h * 0.7), r * 1.01, h * 0.12, couleur or M["rouge"], 24, parent=g)
    cone("Nez", (0, 0, 0.2 + h + r * 1.3), r, 0.0, r * 2.6, couleur or M["rouge"], g)
    cone("Tuyere", (0, 0, 0.1), r * 0.7, r * 0.45, 0.2, M["tuyere"], g)
    for k in range(3):
        a = R(120 * k)
        ail = prisme("Aileron", [(0, 0.2), (0, 0.2 + h * 0.35), (r * 2.4, 0.0), (r * 2.4, 0.15)], -0.012, 0.012, couleur or M["rouge"], parent=g)
        ail.location = (r * math.cos(a), r * math.sin(a), 0); ail.rotation_euler = (0, 0, a)
    return g

# ------------------------------------------------------------------ personnage et balle
import humain as HU
inv = HU.charger("Inventeur"); perso = inv.racine
POS_P = Vector((-1.5, -1.0, 0.0))
balle = sphere("Balle", (0, 0, 0), 0.11, M["balle"], 3)

# ------------------------------------------------------------------ fusees
f1 = petite_fusee("Fusee1"); f1.location = PAD + Vector((0, 0, 0.25))
fl1 = flamme("Flamme1", f1, 0.0, 0.22, 1.1)
f2 = petite_fusee("Fusee2", r=0.55, h=4.2); f2.location = PAD + Vector((0, 0, 0.25))
fl2 = flamme("Flamme2", f2, 0.0, 0.5, 0.9)
# fusee a etages (type Saturn V)
FS = vide("Saturne", PAD + Vector((0, 0, 0.25)))
def etage(nom, z0, r, h, rayures=True, tuyeres=5, parent=None):
    g = vide(nom, (0, 0, z0), parent or FS)
    cylindre(nom + "Corps", (0, 0, h / 2), r, h, M["blanc"], 40, parent=g)
    if rayures:
        for k in range(4):
            a = R(90 * k)
            boite(nom + "Rayure", -0.02, 0.02, -r * 0.39, r * 0.39, 0.2, h * 0.45, M["noir"], parent=g).rotation_euler = (0, 0, a)
            g.children[-1].location = (r * 0.93 * math.cos(a), r * 0.93 * math.sin(a), 0)
    cylindre(nom + "Jupe", (0, 0, 0.12), r * 1.02, 0.24, M["noir"], 40, parent=g)
    for k in range(tuyeres):
        a = R(360 * k / max(1, tuyeres - 1)) if k else 0
        rr = 0 if k == 0 else r * 0.55
        cone(nom + "Tuy", (rr * math.cos(a), rr * math.sin(a), -0.35), r * 0.25, r * 0.12, 0.7, M["tuyere"], g, 20)
    return g
S1 = etage("S1", 0.0, 1.0, 7.0)
for k in range(4):
    a = R(45 + 90 * k)
    ail = prisme("AileronS1", [(0, 0), (0, 1.8), (1.0, 0.0), (1.0, 0.4)], -0.03, 0.03, M["noir"], parent=S1)
    ail.location = (math.cos(a), math.sin(a), 0); ail.rotation_euler = (0, 0, a)
S2 = etage("S2", 7.0, 1.0, 5.0, rayures=False)
S3 = vide("S3", (0, 0, 12.0), FS)
corps3 = cylindre("S3Corps", (0, 0, 2.0), 0.72, 3.6, coque3, 40, parent=S3)
cone("S3Adapt", (0, 0, -0.2), 1.0, 0.72, 0.4, M["blanc"], S3)
cone("S3Tuy", (0, 0, -0.65), 0.3, 0.15, 0.7, M["tuyere"], S3, 20)
# reservoirs internes (visibles en coupe)
cylindre("ResCarbu", (0, 0, 1.05), 0.6, 1.3, M["carbu"], 32, parent=S3)
cylindre("ResLox", (0, 0, 2.75), 0.6, 1.6, M["lox"], 32, parent=S3)
barres("Tuyaux", [((0.35, 0.3, 2.0), (0.35, 0.3, 0.1)), ((-0.3, -0.25, 0.4), (-0.1, -0.1, -0.1)), ((0.35, 0.3, 0.1), (0.1, 0.1, -0.1))], 0.05, M["tuyau"], parent=S3)
def capsule(nom, parent=None, loc=(0, 0, 0)):
    g = vide(nom, loc, parent)
    cone("CapCone", (0, 0, 0.6), 0.72, 0.28, 1.2, M["capsule"], g, 40)
    cylindre("CapNez", (0, 0, 1.28), 0.28, 0.16, M["capsule"], 24, parent=g)
    for k in range(4):
        cylindre("Hublot", (0.52 * math.cos(R(90 * k)), 0.52 * math.sin(R(90 * k)), 0.75), 0.08, 0.03, M["noir"], 16, axe="X", parent=g).rotation_euler = (0, R(-73), R(90 * k))
    return g
CAP = capsule("Capsule", S3, (0, 0, 3.8))
CAP2 = capsule("CapsuleRetour")
bouc = cylindre("Bouclier", (0, 0, -0.04), 0.74, 0.08, M["bouclier"], 40, parent=CAP2)
tour = vide("Tour", (0, 0, 1.36), CAP)
barres("TourEchap", [((0.2 * math.cos(R(120 * k)), 0.2 * math.sin(R(120 * k)), 0), (0, 0, 1.6)) for k in range(3)], 0.03, M["rouge"], parent=tour)
cone("TourNez", (0, 0, 1.9), 0.12, 0.0, 0.6, M["rouge"], tour, 16)
FL_S1 = flamme("FlS1", S1, -0.6, 1.6, 7.0)
FL_S2 = flamme("FlS2", S2, -0.6, 1.2, 5.0)
FL_S3 = flamme("FlS3", S3, -0.95, 0.4, 2.5)
# parachutes
PARAS = vide("Parachutes", (0, 0, 1.3), CAP2)
domes = []
for k, (dx, dy) in enumerate(((0, 0), (2.6, 1.2), (-2.4, 1.6))):
    d = vide("Dome", (dx * 0.8, dy * 0.8, 7.0), PARAS)
    me = bpy.data.meshes.new("Voilure"); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=2.2)
    for v in list(bm.verts):
        if v.co.z < -0.2:
            bm.verts.remove(v)
    bm.to_mesh(me); bm.free()
    vo = nouveau("Voilure", me, M["para_o"] if k % 2 == 0 else M["para_b"], d); vo.scale = (1, 1, 0.6)
    lisse(vo); vo.modifiers.new("ep", "SOLIDIFY").thickness = 0.03
    barres("Suspente", [((2.1 * math.cos(R(a)), 2.1 * math.sin(R(a)), 0), (-dx * 0.8, -dy * 0.8, -6.9)) for a in range(0, 360, 60)], 0.012, M["corde"], parent=d)
    domes.append(d)

# ------------------------------------------------------------------ espace et ocean (decors eloignes)
SP = Vector((40000.0, 0.0, 30000.0))
terre_e = sphere("TerreEsp", tuple(SP + Vector((0, 0, -2300))), 2000, M["terre_esp"], 6)
lune = sphere("Lune", tuple(SP + Vector((-900, 2500, 500))), 180, M["lune"], 5)
etoiles = vide("Etoiles")
for _ in range(700):
    d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
    sphere("Etoile", tuple(d * 900), random.uniform(0.5, 1.6), M["etoile"], 1, parent=etoiles)
OC = Vector((-40000.0, 0.0, 0.0))
boite("Ocean", OC.x - 3000, OC.x + 3000, -3000, 3000, -20, 0.0, M["mer"])

# ------------------------------------------------------------------ fantome du resultat (accroche)
bpy.context.view_layer.update()
fant_root = vide("FantomeRacine", tuple(PAD + Vector((0, 0, 0.25))))
for o in [o for o in FS.children_recursive if o.type == "MESH" and not o.name.startswith(("Fl", "Voilure", "Suspente", "Res", "Tuyaux"))]:
    if any(p.name.startswith(("Fl", "Dome", "Parachutes")) for p in [o.parent] + list(o.parent.children_recursive if False else [])):
        continue
    if o.parent and o.parent.name.startswith(("Fl", "Dome")):
        continue
    g = o.copy(); g.data = o.data.copy(); g.data.materials.clear(); g.data.materials.append(M["fantome"])
    col().objects.link(g); g.parent = None
    g.matrix_world = FS.matrix_world.inverted() @ o.matrix_world
    g.parent = fant_root
    for md in list(g.modifiers):
        g.modifiers.remove(md)
    w = g.modifiers.new("fil", "WIREFRAME"); w.thickness = 0.05
    g.animation_data_clear()
cle(fant_root, "rotation_euler", 0, (0, 0, R(-30)))
cle(fant_root, "rotation_euler", t_pb, (0, 0, R(40)))
cle(fant_root, "scale", 0, (1, 1, 1)); cle(fant_root, "scale", t_pb - 0.35, (1, 1, 1))
cle(fant_root, "scale", t_pb + 0.05, (0, 0, 0), "BACK", "EASE_IN")
visible(fant_root, 0, t_pb + 0.1)

# ------------------------------------------------------------------ trajectoires
def lisse01(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
T_DEC2 = t_largue - 0.5          # decollage de la grande fusee
def z_saturne(t):
    if t < T_DEC2:
        return 0.0
    u = t - T_DEC2
    return 2.0 * u ** 3 + 3.0 * u ** 2
def z_f1(t):
    if t < t_decol - 0.15:
        return 0.0
    if t < t_chute - 0.6:
        u = t - t_decol + 0.15
        return 9.0 * u * u
    tc = t_chute - 0.6; zc = 9.0 * (tc - t_decol + 0.15) ** 2
    u = t - tc
    return max(-0.0, zc - 0.5 * 30.0 * u * u) if u < 3 else 0.0
def rentree(t):
    """Position de la capsule dans l'espace (retour)."""
    u = (t - t_retour + 0.6)
    return SP + Vector((30 - 40 * u, -20 + 10 * u, 160 - 55 * u))

# ------------------------------------------------------------------ animation
# 1. balle lancee
cle(balle, "scale", 0, (0, 0, 0)); cle(balle, "scale", t_lance - 0.3, (0, 0, 0)); cle(balle, "scale", t_lance - 0.2, (1, 1, 1))
cle(balle, "scale", t_brule - 0.3, (1, 1, 1)); cle(balle, "scale", t_brule - 0.2, (0, 0, 0))
# 2. petite fusee
visible(f1, t_brule - 0.35, t_plus - 0.2)
apparait(f1, t_brule - 0.35, 0.3)
cle(fl1, "scale", 0, (0, 0, 0)); cle(fl1, "scale", t_gaz - 0.1, (0, 0, 0)); cle(fl1, "scale", t_gaz + 0.15, (1, 1, 1))
cle(fl1, "scale", t_panne + 0.15, (1, 1, 1)); cle(fl1, "scale", t_panne + 0.5, (0, 0, 0))
# 3. fusee trop lourde
visible(f2, t_plus - 0.2, t_idee - 0.1)
cle(f2, "scale", t_plus - 0.2, (0.27, 0.27, 0.29)); cle(f2, "scale", t_plus + 0.35, (1, 1, 1), "BACK", "EASE_OUT")
cle(fl2, "scale", 0, (0, 0, 0)); cle(fl2, "scale", t_lourd - 0.5, (0, 0, 0)); cle(fl2, "scale", t_lourd - 0.2, (1, 1, 0.6))
cle(fl2, "scale", t_idee - 0.3, (1, 1, 0.6)); cle(fl2, "scale", t_idee - 0.1, (0, 0, 0))
# 4. Saturne : etages empiles
for k, (g, t0) in enumerate(((S1, t_etages - 0.3), (S2, t_empile), (S3, T("several")))):
    z = g.location.z
    cle(g, "location", 0, (0, 0, z + 25)); cle(g, "location", t0, (0, 0, z + 25))
    cle(g, "location", t0 + 0.45, (0, 0, z), "BOUNCE", "EASE_OUT")
for fl, a, b in ((FL_S1, T_DEC2 - 0.3, t_vide - 0.1), (FL_S2, t_vide + 0.1, t_leger + 0.6), (FL_S3, t_leger + 0.8, DUREE)):
    cle(fl, "scale", 0, (0, 0, 0)); cle(fl, "scale", a, (0, 0, 0)); cle(fl, "scale", a + 0.25, (1, 1, 1))
    cle(fl, "scale", b - 0.05, (1, 1, 1)); cle(fl, "scale", b + 0.1, (0, 0, 0))
# l'etage 3 s'etouffe sans air, puis repart avec son oxygene
cle(FL_S3, "scale", t_feu - 0.2, (1, 1, 1)); cle(FL_S3, "scale", t_oxy + 0.2, (0.15, 0.15, 0.1))
cle(FL_S3, "scale", t_reservoir - 0.05, (0.15, 0.15, 0.1)); cle(FL_S3, "scale", t_reservoir + 0.3, (1.3, 1.3, 1.4), "BACK", "EASE_OUT")
cle(FL_S3, "scale", t_espace - 0.1, (1.0, 1.0, 1.0)); cle(FL_S3, "scale", t_retour - 0.6, (0, 0, 0))
# coupe : la coque de l'etage 3 devient transparente
alpha3.default_value = 1.0; alpha3.keyframe_insert("default_value", frame=f(t_porte - 0.2))
alpha3.default_value = 0.12; alpha3.keyframe_insert("default_value", frame=f(t_porte + 0.3))
alpha3.keyframe_insert("default_value", frame=f(t_espace - 0.3))
alpha3.default_value = 1.0; alpha3.keyframe_insert("default_value", frame=f(t_espace))
# fumee au decollage
for k in range(40):
    t0 = T_DEC2 - 0.2 + 0.06 * k
    p = sphere("Fumee", (0, 0, 0), 1.2, M["fumee"], 2)
    a = random.uniform(0, 2 * math.pi)
    cle(p, "location", t0, tuple(PAD + Vector((0, 0, 0.6))))
    cle(p, "location", t0 + 2.2, tuple(PAD + Vector((9 * math.cos(a), 9 * math.sin(a), random.uniform(0.5, 3)))))
    cle(p, "scale", 0, (0, 0, 0)); cle(p, "scale", t0 - 0.01, (0, 0, 0)); cle(p, "scale", t0 + 1.0, (2.5, 2.5, 2.0))
    cle(p, "scale", t0 + 2.2, (3.2, 3.2, 2.4)); cle(p, "scale", t0 + 2.6, (0, 0, 0))
for k in range(10):    # fumee petite fusee + chute
    t0 = t_gaz + 0.08 * k
    p = sphere("Fumee1", (0, 0, 0), 0.25, M["fumee"], 2)
    cle(p, "location", t0, tuple(PAD + Vector((0, 0, 0.4))))
    cle(p, "location", t0 + 1.4, tuple(PAD + Vector((random.uniform(-2, 2), random.uniform(-2, 2), 0.5))))
    cle(p, "scale", 0, (0, 0, 0)); cle(p, "scale", t0 - 0.01, (0, 0, 0)); cle(p, "scale", t0 + 0.8, (2, 2, 1.6)); cle(p, "scale", t0 + 1.4, (0, 0, 0))
t_impact = None
for k in range(400):
    tt = t_chute - 0.6 + k * 0.01
    if z_f1(tt) <= 0.0 and tt > t_chute - 0.4:
        t_impact = tt; break
t_impact = t_impact or t_chute + 0.5
for k in range(14):
    t0 = t_impact + 0.02 * k
    p = sphere("Impact", (0, 0, 0), 0.3, M["fumee"], 2)
    cle(p, "location", t0, tuple(PAD + Vector((1.2, 0.5, 0.3))))
    cle(p, "location", t0 + 1.0, tuple(PAD + Vector((1.2 + random.uniform(-2, 2), 0.5 + random.uniform(-2, 2), random.uniform(0.5, 2.2)))))
    cle(p, "scale", 0, (0, 0, 0)); cle(p, "scale", t0 - 0.01, (0, 0, 0)); cle(p, "scale", t0 + 0.4, (2, 2, 2)); cle(p, "scale", t0 + 1.1, (0, 0, 0))
# largage des etages (ils tombent et tournent)
for g, t0 in ((S1, t_vide - 0.05), (S2, t_leger + 0.65)):
    g["t_lar"] = t0
# trainees de vitesse autour de la fusee
traits = vide("Traits")
for k in range(60):
    a = random.uniform(0, 2 * math.pi); rr = random.uniform(3, 9)
    c = cylindre("Trait", (rr * math.cos(a), rr * math.sin(a), random.uniform(-30, 30)), 0.03, random.uniform(3, 7), M["vitesse"], 6, parent=traits)
    c["v"] = random.uniform(0.8, 1.2)
visible(traits, t_leger - 0.3, t_haut + 1.5)
# etoiles (attachees a la camera : infiniment loin)
visible(etoiles, t_haut + 0.5, t_para - 0.1)
# monde : ciel bleu -> noir -> bleu
bg = bpy.context.scene.world.node_tree.nodes["Background"].inputs[1]; b0 = bg.default_value
for t, v in ((0, 1), (t_leger, 1), (t_haut + 0.5, 0.0), (t_para - 0.15, 0.0), (t_para - 0.1, 1)):
    bg.default_value = b0 * v; bg.keyframe_insert("default_value", frame=f(t))
for fc in _fcurves(bpy.context.scene.world.node_tree):
    for k in fc.keyframe_points:
        if abs(k.co.x - f(t_para - 0.15)) < 0.5:
            k.interpolation = "CONSTANT"
# 6. rentree : capsule rouge, bouclier, eclats
cle_valeur(M["capsule"], "chaud", t_rentree - 0.2, 0.0); cle_valeur(M["capsule"], "chaud", t_rouge, 6.0)
cle_valeur(M["capsule"], "chaud", t_bouclier - 0.1, 6.0); cle_valeur(M["capsule"], "chaud", t_bouclier + 0.4, 0.4)
cle_valeur(M["capsule"], "chaud", t_para - 0.2, 0.0)
cle_valeur(M["bouclier"], "chaud", t_bouclier - 0.1, 0.0); cle_valeur(M["bouclier"], "chaud", t_bouclier + 0.3, 25.0)
cle_valeur(M["bouclier"], "chaud", t_para - 0.3, 20.0); cle_valeur(M["bouclier"], "chaud", t_para - 0.1, 0.0)
cle(bouc, "scale", 0, (0, 0, 0)); cle(bouc, "scale", t_bouclier - 0.1, (0, 0, 0))
cle(bouc, "scale", t_bouclier + 0.3, (1, 1, 2.5), "BACK", "EASE_OUT"); cle(bouc, "scale", t_para - 0.3, (1, 1, 1.0))
mp = M["plasma"]; Np, Lp = mp.node_tree.nodes, mp.node_tree.links
tr_ = Np.new("ShaderNodeBsdfTransparent"); ad_ = Np.new("ShaderNodeAddShader")
Lp.new(tr_.outputs[0], ad_.inputs[0]); Lp.new(Np["Emission"].outputs[0], ad_.inputs[1])
Lp.new(ad_.outputs[0], Np["Material Output"].inputs["Surface"])
lw_ = Np.new("ShaderNodeLayerWeight"); lw_.inputs["Blend"].default_value = 0.5
inv_ = Np.new("ShaderNodeMath"); inv_.operation = "SUBTRACT"; inv_.inputs[0].default_value = 1.0
Lp.new(lw_.outputs["Facing"], inv_.inputs[1])
pw_ = Np.new("ShaderNodeMath"); pw_.operation = "POWER"; pw_.inputs[1].default_value = 2.0; Lp.new(inv_.outputs[0], pw_.inputs[0])
fv_ = Np.new("ShaderNodeValue"); fv_.name = "force"
mm_ = Np.new("ShaderNodeMath"); mm_.operation = "MULTIPLY"; Lp.new(pw_.outputs[0], mm_.inputs[0]); Lp.new(fv_.outputs[0], mm_.inputs[1])
Lp.new(mm_.outputs[0], Np["Emission"].inputs["Strength"])
plasma = vide("Plasma")
pl = cone("PlasmaCone", (0, 0, 1.6), 0.95, 0.05, 3.2, M["plasma"], plasma, 32)
gaine = sphere("Gaine", (0, 0, 0.1), 0.95, M["plasma"], 3, parent=plasma); gaine.scale = (1, 1, 0.45)
cle_valeur(M["plasma"], "Emission", 0, 0.0) if False else None
for t, v in ((0, 0), (t_rentree, 0), (t_rouge, 6), (t_bouclier, 6), (t_bouclier + 0.4, 3), (t_para - 0.3, 3), (t_para - 0.15, 0)):
    cle_valeur(M["plasma"], "force", t, v)
for k in range(40):       # eclats du bouclier
    t0 = t_brule2 - 0.6 + 0.05 * k
    e = sphere("Eclat", (0, 0, 0), random.uniform(0.04, 0.09), M["eclat"], 1)
    e["t0"] = t0; e["d"] = (random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(1.0, 3.0))
ECLATS = [o for o in bpy.data.objects if o.name.startswith("Eclat") and "t0" in o]
# 7. parachutes
for k, d in enumerate(domes):
    cle(d, "scale", 0, (0, 0, 0)); cle(d, "scale", t_para - 0.05 + 0.1 * k, (0.05, 0.05, 0.3))
    cle(d, "scale", t_para + 0.4 + 0.1 * k, (1, 1, 1), "BACK", "EASE_OUT")
visible(PARAS, t_para - 0.1)
def z_cap_ocean(t):
    u = t - (t_para - 0.1); return max(0.15, 45 - 45 * (u / (t_plouf - t_para + 0.1)) ** 0.9) if t < t_plouf else 0.15
for k in range(60):
    e = sphere("Ecume", (0, 0, 0), random.uniform(0.06, 0.16), M["ecume"], 2)
    a = random.uniform(0, 2 * math.pi); rr = random.uniform(0.8, 3.5)
    c = OC
    cle(e, "location", t_plouf, tuple(c + Vector((0, 0, 0.1))))
    cle(e, "location", t_plouf + 0.35, tuple(c + Vector((rr * math.cos(a) * 0.6, rr * math.sin(a) * 0.6, random.uniform(2, 4.5)))))
    cle(e, "location", t_plouf + 0.9, tuple(c + Vector((rr * math.cos(a), rr * math.sin(a), -0.3))))
    cle(e, "scale", 0, (0, 0, 0)); cle(e, "scale", t_plouf - 0.01, (0, 0, 0)); cle(e, "scale", t_plouf + 0.05, (1, 1, 1))
    cle(e, "scale", t_plouf + 0.85, (0.5, 0.5, 0.5)); cle(e, "scale", t_plouf + 0.92, (0, 0, 0))

# ------------------------------------------------------------------ cles image par image
CAP_REST = CAP.location.copy()
_v = (rentree(10.0) - rentree(9.0)).normalized()          # sens du mouvement
DIR_BOUC = (-_v).to_track_quat("Z", "Y").to_euler()       # le bouclier (-Z local) face au mouvement
DIR_TRAINEE = (-_v).to_track_quat("Z", "Y").to_euler()    # la trainee part vers l'arriere
visible(CAP2, t_retour - 0.6)
visible(plasma, t_rentree - 0.3, t_para - 0.1)
def cam_at(t):
    zs = z_saturne(t)
    if t < t_pb:
        a = R(-60) + 0.18 * t
        c = PAD + Vector((0, 0, 9))
        return c + Vector((15 * math.cos(a), 15 * math.sin(a), 0.0)), c, 26
    if t < t_brule - 0.35:
        return Vector((1.5, -8.0, 1.6)), Vector((-0.5, 0, 2.6)), 28
    if t < t_decol - 0.15:
        return PAD + Vector((2.6, -5.5, 1.0)), PAD + Vector((0, 0, 0.9)), 30
    if t < t_plus - 0.2:
        z = z_f1(t)
        return PAD + Vector((5.5, -11.0, 1.4)), PAD + Vector((0, 0, max(1.0, min(z, 30)) + 0.5)), 30
    if t < t_idee - 0.1:
        return PAD + Vector((7.5, -11.5, 2.4)), PAD + Vector((0, 0, 2.8)), 30
    if t < T_DEC2:
        return PAD + Vector((11, -14, 4.0)), PAD + Vector((0, 0, 9.0)), 24
    if t < t_vide - 0.4:
        return PAD + Vector((11, -14, 4.0)), PAD + Vector((0, 0, 9.0 + 0.85 * zs)), 24
    if t < t_porte - 0.25:
        return PAD + Vector((8, -12, zs + 4.0)), PAD + Vector((0, 0, zs + 9)), 24
    if t < t_espace - 0.2:
        return PAD + Vector((5.5, -8.0, zs + 14.5)), PAD + Vector((0, 0, zs + 14.2)), 30
    if t < t_retour - 0.6:
        u = t - t_espace + 0.2
        c = SP + Vector((20 * u, 30 * u, 0))
        return c + Vector((-9, -14, 5)), c + Vector((0, 0, 3)), 30
    if t < t_para - 0.1:
        c = rentree(t)
        return c + Vector((5.0, -7.0, 2.5)), c, 30
    if t < t_plouf + 1.0:
        z = z_cap_ocean(t)
        return OC + Vector((9, -16, max(1.8, z * 0.6))), OC + Vector((0, 0, z + 2.5)), 30
    u = (t - t_plouf - 1.0) / (DUREE - t_plouf - 1.0)
    return OC + Vector((9 + 6 * u, -16 - 10 * u, 2.5 + 4 * u)), OC + Vector((0, 0, 1.0)), 30

for fr in range(1, f(DUREE) + 1):
    t = (fr - 1) / FPS
    # balle
    if t_lance - 0.3 <= t <= t_brule - 0.2:
        u = t - t_lance + 0.2
        z = 1.6 + 9.0 * u - 0.5 * 9.81 * u * u
        balle.location = POS_P + Vector((0.4 + 0.25 * u, 0.0, max(0.11, z))); balle.keyframe_insert("location", frame=fr)
    # petite fusee
    z = z_f1(t)
    f1.location = PAD + Vector((0.4 * max(0, t - t_chute + 0.6) if t > t_chute - 0.6 else 0, 0, 0.25 + z))
    f1.rotation_euler = (0, R(min(80, 60 * max(0.0, t - t_chute + 0.6))) if t > t_chute - 0.6 else 0, 0)
    f1.keyframe_insert("location", frame=fr); f1.keyframe_insert("rotation_euler", frame=fr)
    # trop lourde : elle tremble
    if t_lourd - 0.5 <= t <= t_idee:
        f2.location = PAD + Vector((0.03 * math.sin(t * 70), 0.03 * math.cos(t * 53), 0.25)); f2.keyframe_insert("location", frame=fr)
    # Saturne
    zs = z_saturne(t)
    FS.location = PAD + Vector((0, 0, 0.25 + zs)); FS.keyframe_insert("location", frame=fr)
    FS.rotation_euler = (0, 0, 0); FS.keyframe_insert("rotation_euler", frame=fr)
    for g, zl in ((S1, 0.0), (S2, 7.0)):
        tl = g["t_lar"]
        if t >= tl:
            u = t - tl
            g.location = (1.5 * u, 0.8 * u, zl - (z_saturne(t) - z_saturne(tl)) - 6 * u * u)
            g.rotation_euler = (R(25 * u), R(-30 * u), 0)
            g.keyframe_insert("location", frame=fr); g.keyframe_insert("rotation_euler", frame=fr)
    # traits de vitesse (defilent vers le bas autour de la fusee)
    if t_leger - 0.3 <= t <= t_haut + 1.6:
        traits.location = PAD + Vector((0, 0, zs + 12 - ((t * 120) % 60) + 30)); traits.keyframe_insert("location", frame=fr)
    # capsule : dans l'espace puis rentree puis ocean
    if t >= t_retour - 0.6:
        if CAP.parent is not None and t < t_para - 0.1:
            pass
        if t < t_para - 0.1:
            p = rentree(t); rot = DIR_BOUC
        else:
            p = OC + Vector((0, 0, z_cap_ocean(t) + (0.08 * math.sin(t * 2.4) if t > t_plouf else 0))); rot = (R(4 * math.sin(t * 1.7)) if t > t_plouf else 0, 0, 0)
        CAP2.location = p; CAP2.rotation_euler = rot
        CAP2.keyframe_insert("location", frame=fr); CAP2.keyframe_insert("rotation_euler", frame=fr)
        plasma.location = p; plasma.rotation_euler = DIR_TRAINEE
        plasma.keyframe_insert("location", frame=fr); plasma.keyframe_insert("rotation_euler", frame=fr)
    elif t >= t_espace - 0.2:
        # le dernier etage vole vers la Lune
        u = t - t_espace + 0.2
        FS.location = SP + Vector((20 * u, 30 * u, 0)); FS.rotation_euler = (R(-50), R(0), R(-30))
        FS.keyframe_insert("location", frame=fr); FS.keyframe_insert("rotation_euler", frame=fr)
    for e in ECLATS:
        if e["t0"] <= t <= e["t0"] + 0.8:
            u = (t - e["t0"]) / 0.8
            p = rentree(t) - _v * (u * 5.0) + Vector(e["d"]) * u * 1.2
            e.location = p; e.keyframe_insert("location", frame=fr)
            e.scale = (1 - u,) * 3; e.keyframe_insert("scale", frame=fr)
        elif abs(t - e["t0"] + 0.05) < 0.03 or abs(t - e["t0"] - 0.85) < 0.03:
            e.scale = (0, 0, 0); e.keyframe_insert("scale", frame=fr)
    # personnage
    if t < t_largue + 1.0:
        if t_lance - 0.3 <= t <= t_lance + 0.2:
            pose = {**HU.POSES["debout"], "RightArm": (0.3, -0.1, 1), "RightForeArm": (0.1, 0, 1)}
        else:
            pose = HU.POSES["admire"]
        inv.poser(pose)
        perso.location = POS_P if t < t_brule - 0.35 else POS_P + Vector((-1.5, -1.5, 0))
        perso.rotation_euler = (0, 0, R(0) if t < t_brule - 0.35 else R(40))
        perso.location.z = -inv.au_sol() + 0.0
        perso.keyframe_insert("location", frame=fr); perso.keyframe_insert("rotation_euler", frame=fr)
        inv.cle(fr)
    p, v, lens = cam_at(t)
    cam.location = p; cam.keyframe_insert("location", frame=fr)
    cvise.location = v; cvise.keyframe_insert("location", frame=fr)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=fr)
    etoiles.location = cam.location; etoiles.keyframe_insert("location", frame=fr)
visible(perso, 0, t_largue + 1.0)
visible(FS, t_etages - 0.3, t_retour - 0.6)
# la capsule quitte la fusee au retour (on la detache)
bpy.context.view_layer.update()
for ob in (cam, cvise):
    constant(ob, "location")
for fc in _fcurves(cam.data):
    for k in fc.keyframe_points:
        k.interpolation = "CONSTANT"
rendu(s, samples=12)
s.render.use_motion_blur = False
lancer(s, os.path.join(ICI, "frames"))

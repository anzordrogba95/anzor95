"""Video 'How the car was invented' : evolution probleme -> solution, de la pierre trainee a la voiture.
python scene_voiture.py [--test 1,5,9] [--range 1:1440] [--out DOSSIER]"""
import sys, math, random, json, os
sys.path.insert(0, "/home/user/outils")
import bpy, bmesh
from mathutils import Vector, Matrix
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

DUREE = 60.0
s = init(DUREE, graine=7)
XB = 40.0           # atelier ou la voiture est terminee

if os.environ.get("REALISTE") == "1":
    import realiste
    realiste.REMPLACE["Terre"] = lambda m: realiste._pbr(m, "brown_mud_rocks_01", 2.5, relief=0.5)

# ------------------------------------------------------------------ temps cles
t_bloc = T("problem"); t_tire = T("moving"); t_sueur = T("exhausting")
t_rond = T("slide"); t_roule = T("rolls"); t_porte1 = T("carrying"); t_porte2 = T("back")
t_idee = T("Then"); t_roue = T("wheel"); t_deux = T("two"); t_essieu = T("axle"); t_plat = T("platform"); t_char = T("cart")
t_pousse0 = T("But", 2); t_moteur = T("engine"); t_vapeur = T("steam"); t_fume = T("smoky")
t_petit = T("small"); t_essence = T("gasoline"); t_vite = T("fast"); t_bosse = T("bump") + 0.05
t_ressort = T("springs"); t_pneu = T("rubber"); t_volant = T("steering"); t_tourne = T("wheel", 3)
t_pluie = T("when"); t_tremp = T("soaked"); t_acier = T("steel"); t_cadre = T("frame"); t_pan = T("metal")
t_toit = T("roof"); t_portes = T("doors"); t_pb = T("windshield"); t_int = T("Inside")
t_sieges = T("comfy"); t_cein = T("seat", 2); t_phares = T("Headlights"); t_nuit = T("night")
t_peint = T("shiny"); t_route = T("hit"); t_bravo = T("Congratulations")

# ------------------------------------------------------------------ materiaux
def mat_peint(nom, rgb, rough=0.18):
    """Acier brut, puis peinture qui balaie la voiture de l'avant vers l'arriere (seuil sur X monde)."""
    m = bpy.data.materials.new(nom); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    out = N["Material Output"]; pe = N["Principled BSDF"]
    pe.inputs["Base Color"].default_value = (*rgb, 1); pe.inputs["Roughness"].default_value = rough
    pe.inputs["Coat Weight"].default_value = 0.8; pe.inputs["Coat Roughness"].default_value = 0.04
    alu = N.new("ShaderNodeBsdfPrincipled")
    alu.inputs["Base Color"].default_value = (0.60, 0.61, 0.63, 1); alu.inputs["Metallic"].default_value = 0.8
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4.0
    rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.32; rr.inputs["To Max"].default_value = 0.55
    L.new(nz.outputs["Fac"], rr.inputs["Value"]); L.new(rr.outputs[0], alu.inputs["Roughness"])
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    seuil = N.new("ShaderNodeValue"); seuil.name = "seuil"; seuil.outputs[0].default_value = 1000.0
    d = N.new("ShaderNodeMath"); d.operation = "SUBTRACT"; L.new(sep.outputs["X"], d.inputs[0]); L.new(seuil.outputs[0], d.inputs[1])
    fac = N.new("ShaderNodeMapRange"); fac.inputs["From Min"].default_value = -0.06; fac.inputs["From Max"].default_value = 0.06
    L.new(d.outputs[0], fac.inputs["Value"])
    mix = N.new("ShaderNodeMixShader"); L.new(fac.outputs[0], mix.inputs[0])
    L.new(alu.outputs[0], mix.inputs[1]); L.new(pe.outputs[0], mix.inputs[2])
    band = N.new("ShaderNodeMath"); band.operation = "ABSOLUTE"; L.new(d.outputs[0], band.inputs[0])
    bw = N.new("ShaderNodeMapRange"); bw.inputs["From Min"].default_value = 0.0; bw.inputs["From Max"].default_value = 0.12
    bw.inputs["To Min"].default_value = 1.0; bw.inputs["To Max"].default_value = 0.0; L.new(band.outputs[0], bw.inputs["Value"])
    ecl = N.new("ShaderNodeValue"); ecl.name = "eclat"; ecl.outputs[0].default_value = 0.0
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L.new(bw.outputs[0], mu.inputs[0]); L.new(ecl.outputs[0], mu.inputs[1])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.85, 0.7, 1); L.new(mu.outputs[0], em.inputs["Strength"])
    add = N.new("ShaderNodeAddShader"); L.new(mix.outputs[0], add.inputs[0]); L.new(em.outputs[0], add.inputs[1])
    L.new(add.outputs[0], out.inputs["Surface"])
    return m

PEINTURES = [mat_peint("CarRouge", (0.75, 0.02, 0.02)), mat_peint("CarNoir", (0.015, 0.015, 0.018), 0.15)]
M = dict(
    terrain=mat_terrain(), terre=mat("Terre", (0.42, 0.30, 0.18), 0.95, bruit=0.4, echelle=6),
    route=mat("Route", (0.12, 0.12, 0.13), 0.8), ligne=mat("Marquage", (0.95, 0.95, 0.9), 0.6),
    pierre=mat_pierre("Pierre", (0.78, 0.72, 0.62)), bois=mat("Bois", (0.40, 0.22, 0.09), 0.8),
    planche=mat("Planche", (0.55, 0.34, 0.16), 0.7, bruit=0.45, echelle=18),
    roue=mat("BoisRoue", (0.48, 0.28, 0.12), 0.6, bruit=0.3, echelle=25),
    corde=mat("Corde", (0.75, 0.62, 0.38), 0.9), fonte=mat("Fonte", (0.05, 0.05, 0.055), 0.45, metal=0.7),
    laiton=mat("Laiton", (0.85, 0.6, 0.22), 0.25, metal=1.0), acier=mat("Acier", (0.55, 0.57, 0.6), 0.35, metal=0.9),
    chrome=mat("Chrome", (0.92, 0.92, 0.94), 0.08, metal=1.0), pneu=mat("Pneu", (0.03, 0.03, 0.03), 0.8),
    vitre=mat("Vitre", (0.05, 0.08, 0.12), 0.03, metal=0.4, alpha=0.35),
    cuir=mat("Cuir", (0.36, 0.16, 0.06), 0.45), ceinture=mat("Ceinture", (0.04, 0.04, 0.05), 0.6),
    ressort=mat("Ressort", (1.0, 0.72, 0.0), 0.3, metal=0.5),
    peau=mat("Peau", (0.85, 0.55, 0.38), 0.6), pull=mat("Pull", (0.85, 0.12, 0.08), 0.7), jean=mat("Jean", (0.1, 0.2, 0.5), 0.8),
    fumee=mat("Fumee", (0.55, 0.55, 0.57), 1.0), poussiere=mat("Poussiere", (0.55, 0.45, 0.32), 1.0),
    goutte=mat("Goutte", (0.4, 0.7, 1.0), 0.05), pluie=mat_emission("Pluie", (0.75, 0.85, 1.0), 0.6),
    etincelle=mat_emission("Etincelle", (1.0, 0.55, 0.1), 25.0), fantome=mat_emission("Fantome", (0.1, 0.75, 1.0), 4.0),
    halo=mat_emission("HaloRoue", (1.0, 0.8, 0.3), 0.0),
    tronc=mat("Tronc", (0.35, 0.18, 0.06), 0.9), feuilles=mat("Feuilles", (0.1, 0.5, 0.08), 0.8),
)
phare_m = mat_emission("Phare", (1.0, 0.95, 0.8), 0.3)
M["peint"], M["peint_noir"] = PEINTURES

ciel_vif(1.0, nuages=False)
sol = soleil(4.5, (52, -10, -35))
cam, cvise = camera(30)

# ------------------------------------------------------------------ decor : une rue de ville
import ville
if os.environ.get("REALISTE") == "1":
    ville.textures_reelles()
MV, Y_FAC = ville.rue(x0=-60, x1=420, x_asphalte=45.5)
if os.environ.get("REALISTE") == "1":
    ville.mobilier(Y_FAC, x0=-50, x1=300)

# ------------------------------------------------------------------ outils geometrie
def tore(nom, Rg, r, m, parent=None, n=40, k=12, axe="Y"):
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    rows = []
    for i in range(n):
        a = 2 * math.pi * i / n; row = []
        for j in range(k):
            b = 2 * math.pi * j / k
            rr = Rg + r * math.cos(b); h = r * math.sin(b)
            p = (rr * math.cos(a), h, rr * math.sin(a)) if axe == "Y" else (rr * math.cos(a), rr * math.sin(a), h)
            row.append(bm.verts.new(p))
        rows.append(row)
    for i in range(n):
        for j in range(k):
            bm.faces.new([rows[i][j], rows[(i + 1) % n][j], rows[(i + 1) % n][(j + 1) % k], rows[i][(j + 1) % k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return lisse(nouveau(nom, me, m, parent))

def arrondi(ob, l=0.04, seg=3):
    b = ob.modifiers.new("arrondi", "BEVEL"); b.width = l; b.segments = seg; b.limit_method = "ANGLE"
    b.harden_normals = True; lisse(ob)
    return ob

def bo(nom, x0, x1, y0, y1, z0, z1, m, parent, l=0.0, origine=None):
    o = boite(nom, x0, x1, y0, y1, z0, z1, m, origine=origine, parent=parent)
    if l:
        arrondi(o, l)
    return o

def arc_garde(nom, xc, zc, Rg, y0, y1, m, parent, a0=8, a1=172, ep=0.03):
    ext = [(xc + Rg * math.cos(R(a)), zc + Rg * math.sin(R(a))) for a in range(a0, a1 + 1, 6)]
    inn = [(xc + (Rg - ep) * math.cos(R(a)), zc + (Rg - ep) * math.sin(R(a))) for a in range(a1, a0 - 1, -6)]
    o = prisme(nom, ext + inn, y0, y1, m, origine=(xc, (y0 + y1) / 2, zc), parent=parent)
    return arrondi(o, 0.012, 2)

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

# ------------------------------------------------------------------ vehicule (tout est enfant de V)
V = vide("Vehicule")

bloc = bo("BlocPierre", -0.6, 0.6, -0.5, 0.5, 0.0, 0.8, M["pierre"], V, l=0.06)

# roues : pivot (braquage Z) > Rot (rotation Y) > bois / pneu / jante
R_BOIS, Z_ROUE = 0.40, 0.42
def roue(nom, parent, y):
    piv = vide("Pivot" + nom, (0, y, Z_ROUE), parent)
    rot = vide("Rot" + nom, (0, 0, 0), piv)
    me = bpy.data.meshes.new("RoueBois"); bm = bmesh.new()
    for k in range(10):
        a = 2 * math.pi * k / 10
        barre_bm(bm, (0, 0, 0), (0.37 * math.cos(a), 0, 0.37 * math.sin(a)), 0.022, 6)
    bm.to_mesh(me); bm.free()
    bois = lisse(nouveau("Rayons" + nom, me, M["roue"], rot))
    jante_b = tore("Jante" + nom, R_BOIS, 0.045, M["roue"], rot)
    moyeu = cylindre("Moyeu" + nom, (0, 0, 0), 0.08, 0.2, M["fonte"], 16, axe="Y", parent=rot)
    pneu = tore("Pneu" + nom, R_BOIS + 0.02, 0.075, M["pneu"], rot, n=48, k=14)
    disque = cylindre("JanteAcier" + nom, (0, 0, 0), 0.33, 0.1, M["chrome"], 32, axe="Y", parent=rot)
    enjol = cylindre("Enjoliveur" + nom, (0, -0.06 if y < 0 else 0.06, 0), 0.12, 0.04, M["peint"], 24, axe="Y", parent=rot)
    return dict(piv=piv, rot=rot, bois=[bois, jante_b], moyeu=moyeu, pneu=pneu, acier=[disque, enjol])

essAr = vide("EssieuAr", (0, 0, 0), V)
essAv = vide("EssieuAv", (1.3, 0, 0), V)
RG = roue("ArG", essAr, -0.8); RD = roue("ArD", essAr, 0.8)
AG = roue("AvG", essAv, -0.8); AD = roue("AvD", essAv, 0.8)
ROUES = [RG, RD, AG, AD]
axeAr = cylindre("Axe", (0, 0, Z_ROUE), 0.04, 1.6, M["fonte"], 12, axe="Y", parent=essAr)
axeAv = cylindre("Axe", (0, 0, Z_ROUE), 0.04, 1.6, M["fonte"], 12, axe="Y", parent=essAv)

plateau = vide("Plateau", (0, 0, 0.76), V)
for k in range(5):
    y0 = -0.65 + k * 0.262
    bo("Planche", -1.1, 1.1, y0, y0 + 0.25, -0.04, 0.04, M["planche"], plateau, l=0.01)
for x in (-0.8, 0.8):
    bo("Traverse", x - 0.05, x + 0.05, -0.62, 0.62, -0.1, -0.04, M["planche"], plateau)
brancards = vide("Brancards", (1.1, 0, 0.76), V)
for y in (-0.45, 0.45):
    cylindre("Brancard", (0.75, y, 0), 0.035, 1.5, M["bois"], 10, axe="X", parent=brancards)
cylindre("Poignee", (1.45, 0, 0), 0.035, 0.95, M["bois"], 10, axe="Y", parent=brancards)

# banc + conducteur assis
banc = vide("Banc", (-0.6, 0, 0.80), V)
bo("Assise", -0.27, 0.27, -0.6, 0.6, 0.0, 0.2, M["planche"], banc, l=0.02)
bo("Dossier", -0.32, -0.24, -0.6, 0.6, 0.2, 0.7, M["planche"], banc, l=0.02)
import humain as HU
conducteur = HU.charger("Conducteur")
conducteur.poser(HU.POSES["assis"]); conducteur.cle(1)
bpy.context.view_layer.update()
_h = conducteur.arm.matrix_world @ conducteur.P["Hips"].head
pilote = conducteur.racine
pilote.parent = V
POS_PIL = Vector((-0.6, 0.3, 1.13)) - _h
pilote.location = POS_PIL

# machine a vapeur
vapeur = vide("Vapeur", (0.85, 0, 0.8), V)
cylindre("Chaudiere", (0, 0, 0.65), 0.42, 1.3, M["fonte"], 32, parent=vapeur)
for z in (0.25, 0.65, 1.05):
    cylindre("Cerclage", (0, 0, z), 0.435, 0.05, M["laiton"], 32, parent=vapeur)
cylindre("Cheminee", (0, 0, 1.75), 0.1, 0.9, M["fonte"], 16, parent=vapeur)
cylindre("Chapeau", (0, 0, 2.2), 0.16, 0.08, M["laiton"], 16, parent=vapeur)
cylindre("Foyer", (0.35, 0, 0.2), 0.16, 0.3, M["laiton"], 16, axe="X", parent=vapeur)

# petit moteur a essence
moteur = vide("Moteur", (1.0, 0, 0.8), V)
bo("Carter", -0.25, 0.25, -0.22, 0.22, 0.0, 0.25, M["fonte"], moteur, l=0.03)
for y in (-0.1, 0.1):
    for k in range(5):
        cylindre("Ailette", (0, y, 0.3 + k * 0.05), 0.11, 0.02, M["acier"], 20, parent=moteur)
    cylindre("Culasse", (0, y, 0.56), 0.08, 0.05, M["pull"], 16, parent=moteur)
cylindre("Volant", (0, 0.3, 0.15), 0.18, 0.04, M["chrome"], 32, axe="Y", parent=moteur)
cylindre("Reservoir", (-0.45, 0, 0.35), 0.1, 0.35, M["pull"], 16, axe="Y", parent=moteur)

# ressorts (helices jaunes) entre axe et plateau
ressorts = []
for ess, xs in ((essAr, 0.0), (essAv, 0.0)):
    for y in (-0.55, 0.55):
        pts = [(xs + 0.07 * math.cos(a / 3.0), y + 0.07 * math.sin(a / 3.0), Z_ROUE + 0.02 + (0.70 - Z_ROUE - 0.02) * a / (3.0 * 2 * math.pi * 6))
               for a in [i * 0.5 for i in range(int(3.0 * 2 * math.pi * 6 / 0.5) + 1)]]
        r_ = courbe("Ressort", pts, 0.014, M["ressort"], parent=ess)
        ressorts.append(r_)

# direction
direction = vide("Direction", (0, 0.3, 0), V)
barres("Colonne", [((0.45, 0, 0.82), (-0.02, 0, 1.34))], 0.025, M["fonte"], parent=direction)
volant = tore("VolantDir", 0.19, 0.022, M["fonte"], direction, n=32, k=8, axe="Z")
volant.location = (-0.04, 0, 1.36); volant.rotation_euler = (0, R(-43), 0)
barres("Branche", [((-0.04 - 0.19 * math.cos(R(43)), 0, 1.36 - 0.19 * math.sin(R(43))), (-0.04 + 0.19 * math.cos(R(43)), 0, 1.36 + 0.19 * math.sin(R(43))))],
       0.015, M["fonte"], parent=direction)

# ---- carrosserie (voiture des annees 30)
cage = barres("Cage", [((x, y, 0.8), (x, y, 2.14)) for x in (0.5, -0.6, -1.65) for y in (-0.62, 0.62)] +
              [((0.5, y, 2.14), (-1.65, y, 2.14)) for y in (-0.62, 0.62)] + [((x, -0.62, 2.14), (x, 0.62, 2.14)) for x in (0.5, -1.65)] +
              [((1.95, y, 0.8), (-1.65, y, 0.8)) for y in (-0.6, 0.6)] + [((1.95, -0.6, 0.8), (1.95, 0.6, 0.8))],
              0.028, M["acier"], origine=(0, 0, 0.8), parent=V)
PANNEAUX = []
def panneau(o):
    PANNEAUX.append(o); return o
panneau(bo("Capot", 0.55, 1.95, -0.5, 0.5, 0.78, 1.28, M["peint"], V, l=0.09, origine=(1.25, 0, 1.0)))
calandre = bo("Calandre", 1.95, 2.02, -0.42, 0.42, 0.8, 1.27, M["chrome"], V, l=0.02, origine=(1.98, 0, 1.0))
for k in range(9):
    y = -0.34 + k * 0.085
    bo("Grille", 0.04, 0.05, y - 0.012, y + 0.012, -0.15, 0.22, M["fonte"], calandre)
gardes = []
for xc in (1.3, -1.3):
    for y0, y1 in ((-0.97, -0.63), (0.63, 0.97)):
        gardes.append(panneau(arc_garde("Garde", xc, Z_ROUE, 0.57, y0, y1, M["peint_noir"], V)))
cote_g = panneau(bo("CoteG", -1.65, 0.55, -0.67, -0.62, 0.62, 1.36, M["peint"], V, l=0.02, origine=(-0.55, -0.645, 1.0)))
cote_d = panneau(bo("CoteD", -1.65, 0.55, 0.62, 0.67, 0.62, 1.36, M["peint"], V, l=0.02, origine=(-0.55, 0.645, 1.0)))
panneau(bo("Arriere", -1.7, -1.65, -0.67, 0.67, 0.62, 1.36, M["peint"], V, l=0.02, origine=(-1.67, 0, 1.0)))
panneau(bo("Coffre", -2.15, -1.62, -0.56, 0.56, 0.66, 1.22, M["peint"], V, l=0.12, origine=(-1.9, 0, 0.95)))
for y0, y1 in ((-0.97, -0.63), (0.63, 0.97)):
    panneau(bo("Marchepied", -0.78, 0.78, y0, y1, 0.48, 0.53, M["peint_noir"], V, l=0.01, origine=(0, (y0 + y1) / 2, 0.5)))
pare_chocs = [bo("PareChoc", 2.15, 2.25, -0.95, 0.95, 0.42, 0.54, M["chrome"], V, l=0.03, origine=(2.2, 0, 0.48)),
              bo("PareChoc", -2.38, -2.28, -0.95, 0.95, 0.42, 0.54, M["chrome"], V, l=0.03, origine=(-2.33, 0, 0.48))]
toit = vide("Toit", (-0.55, 0, 1.36), V)
bo("Pavillon", -1.08, 1.0, -0.68, 0.68, 0.76, 0.86, M["peint_noir"], toit, l=0.06)
barres("Montants", [((1.05, y, 0.0), (0.97, y, 0.78)) for y in (-0.64, 0.64)] + [((-1.12, y, 0.0), (-1.05, y, 0.78)) for y in (-0.64, 0.64)] +
       [((-0.05, y, 0.0), (-0.05, y, 0.78)) for y in (-0.645, 0.645)], 0.035, M["peint_noir"], parent=toit)
portes = []
for cote in (-1, 1):
    ch = vide("Charniere", (0.36, cote * 0.69, 0), V)
    bo("Porte", -0.88, 0.0, -0.022, 0.022, 0.64, 1.36, M["peint"], ch, l=0.015)
    bo("Poignee", -0.8, -0.68, cote * 0.03 - 0.012, cote * 0.03 + 0.012, 1.17, 1.2, M["chrome"], ch)
    portes.append((cote, ch))
vitres = vide("Vitres", (0, 0, 0), V)
pb = bo("PareBrise", 0.47, 0.5, -0.6, 0.6, 1.37, 2.11, M["vitre"], vitres)
for cote in (-1, 1):
    bo("VitreCote", -1.6, 0.44, cote * 0.645 - 0.008, cote * 0.645 + 0.008, 1.37, 2.11, M["vitre"], vitres)
bo("Lunette", -1.68, -1.65, -0.5, 0.5, 1.42, 2.02, M["vitre"], vitres)
phares = []
for y in (-0.62, 0.62):
    ph_ = vide("Phare", (1.72, y, 1.12), V)
    cylindre("Corps", (0, 0, 0), 0.14, 0.2, M["chrome"], 24, axe="X", parent=ph_)
    cylindre("Verre", (0.1, 0, 0), 0.12, 0.02, phare_m, 24, axe="X", parent=ph_)
    barres("Support", [((0, 0, -0.12), (-0.05, -0.12 if y < 0 else 0.12, -0.32))], 0.02, M["chrome"], parent=ph_)
    sp = bpy.data.lights.new("Faisceau", "SPOT"); sp.spot_size = R(55); sp.spot_blend = 0.4; sp.energy = 0
    sp.color = (1.0, 0.92, 0.75); sp.shadow_soft_size = 0.05
    so = bpy.data.objects.new("Faisceau", sp); col().objects.link(so); so.parent = ph_
    so.location = (0.15, 0, 0); so.rotation_euler = (0, R(-83), 0)
    phares.append((ph_, sp))
# sieges + ceintures (interieur)
sieges, ceintures = [], []
for x in (-0.35, -1.25):
    for y in (-0.32, 0.32):
        sg = vide("Siege", (x, y, 0.80), V)
        bo("Coussin", -0.25, 0.22, -0.24, 0.24, 0.0, 0.2, M["cuir"], sg, l=0.05)
        dos = bo("DosSiege", -0.33, -0.2, -0.24, 0.24, 0.12, 0.8, M["cuir"], sg, l=0.05)
        sieges.append(sg)
        ext = -1 if y < 0 else 1
        c_ = courbe("Ceinture", [(-0.19, ext * 0.2, 0.74), (-0.02, 0.0, 0.42), (0.2, -ext * 0.2, 0.22)], 0.018, M["ceinture"], parent=sg)
        ceintures.append(c_)

# ------------------------------------------------------------------ fantome du resultat (accroche)
bpy.context.view_layer.update()
fant_root = vide("FantomeRacine", (0, 0, 0))
fant = []
src = PANNEAUX + [o for o in toit.children_recursive] + [o for _, ch in portes for o in ch.children] + \
      [o for o in vitres.children] + [r["pneu"] for r in ROUES] + [calandre] + pare_chocs
for o in src:
    if o.type != "MESH":
        continue
    g = o.copy(); g.data = o.data.copy(); g.data.materials.clear(); g.data.materials.append(M["fantome"])
    col().objects.link(g); g.parent = None; g.matrix_world = o.matrix_world.copy()
    g.parent = fant_root; g.matrix_parent_inverse = fant_root.matrix_world.inverted()
    for md in list(g.modifiers):
        if md.type != "BEVEL":
            g.modifiers.remove(md)
    w = g.modifiers.new("fil", "WIREFRAME"); w.thickness = 0.018
    g.animation_data_clear()
    fant.append(g)
cle(fant_root, "rotation_euler", 0, (0, 0, R(-20)))
cle(fant_root, "rotation_euler", t_bloc, (0, 0, R(25)))
cle(fant_root, "scale", 0, (1, 1, 1)); cle(fant_root, "scale", t_bloc - 0.35, (1, 1, 1))
cle(fant_root, "scale", t_bloc + 0.05, (0, 0, 0), "BACK", "EASE_IN")
visible(fant_root, 0, t_bloc + 0.1)

# ------------------------------------------------------------------ bonhomme debout (tire, puis pousse)
inventeur = HU.charger("Inventeur")
marcheur = inventeur.racine
corde = barres("Corde", [((0.6, 0, 0.55), (1.95, 0, 1.42))], 0.022, M["corde"], parent=V)
visible(corde, t_bloc, t_idee)
gouttes = [sphere("Sueur", (0, 0, 0), 0.05, M["goutte"], 2) for _ in range(3)]

# ------------------------------------------------------------------ trajectoire du vehicule
def lisse_s(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
def lisse5(u):
    u = min(1.0, max(0.0, u)); return u ** 3 * (u * (6 * u - 15) + 10)
NSAC = 5; PER = (t_rond - 0.2 - t_tire) / NSAC
def xV(t):
    if t < t_tire:
        return 0.0
    if t < t_rond:
        k = min(NSAC - 1, int((t - t_tire) / PER)); u = (t - t_tire - k * PER) / 0.32
        return 0.24 * k + 0.24 * lisse_s(u)
    x = 1.2
    if t < t_roule:
        return x
    if t < t_idee:
        return x + 4.0 * lisse_s((t - t_roule) / (t_idee - 0.2 - t_roule))
    x = 5.2
    t_p = T("push") - 0.3
    if t < t_p:
        return x
    if t < t_moteur:
        return x + 1.8 * lisse_s((t - t_p) / (t_moteur - 0.9 - t_p))
    x = 7.0
    t_v0 = T("works")
    if t < t_v0:
        return x
    if t < t_petit - 0.4:
        return x + 1.3 * (t - t_v0) / (t_petit - 0.4 - t_v0)
    x = 8.3
    if t < t_vite:
        return x
    t_arr = t_ressort - 0.9
    if t < t_arr:
        return x + (XB - x) * lisse5((t - t_vite) / (t_arr - t_vite))
    if t < t_route + 0.1:
        return XB
    u = t - t_route - 0.1
    return XB + 0.5 * 5.5 * u * u
X_BOSSE = xV(t_bosse) + 1.3 + 0.1
cylindre("Bosse", (X_BOSSE, 0, -0.42), 0.55, 7.6, MV["paves"], 32, axe="Y")

def zV(t):
    z = 0.055 * lisse_s((t - t_pneu) / 0.3)
    if t_bosse <= t <= t_bosse + 0.45:
        z += 0.32 * math.sin(math.pi * (t - t_bosse) / 0.45)
    return z
def tangage(t):
    if t_bosse - 0.05 <= t <= t_bosse + 0.6:
        u = (t - t_bosse + 0.05) / 0.65
        return R(-9) * math.sin(math.pi * u) * (1 - u) * 1.6
    return 0.0

# ------------------------------------------------------------------ animation
# 1. la pierre : on la tire
apparait(bloc, t_bloc, 0.4)
cle(bloc, "location", 0, (0, 0, 0))
cle(bloc, "location", t_rond + 0.15, (0, 0, 0)); cle(bloc, "location", t_rond + 0.45, (0, 0, 0.3), "BACK", "EASE_OUT")
cle(bloc, "location", t_idee - 0.04, (0, 0, 0.3), "CONSTANT"); cle(bloc, "location", t_idee, (0, 0, 0))
cle(bloc, "location", t_deux - 0.3, (0, 0, 0)); cle(bloc, "location", t_deux + 0.25, (0, 0, 0.8), "BACK", "EASE_OUT")
disparait(bloc, t_moteur - 0.6, 0.3)
# poussiere a chaque a-coup
for k in range(NSAC):
    t0 = t_tire + k * PER + 0.05
    for j in range(4):
        p = sphere("Poussiere", (0, 0, 0), 0.08, M["poussiere"], 2)
        a = random.uniform(0, 2 * math.pi)
        x0 = xV(t0) - 0.6 + random.uniform(-0.1, 0.3)
        cle(p, "location", t0, (x0, random.uniform(-0.5, 0.5), 0.05))
        cle(p, "location", t0 + 0.7, (x0 - random.uniform(0.2, 0.6), random.uniform(-0.8, 0.8), random.uniform(0.25, 0.5)))
        cle(p, "scale", 0, (0, 0, 0)); cle(p, "scale", t0 - 0.01, (0, 0, 0)); cle(p, "scale", t0 + 0.2, (1.4, 1.4, 1.1))
        cle(p, "scale", t0 + 0.75, (0, 0, 0))
# sueur
for k, g in enumerate(gouttes):
    t0 = t_sueur + k * 0.18
    x0 = xV(t0) + 1.95
    cle(g, "scale", 0, (0, 0, 0)); cle(g, "scale", t0 - 0.01, (0, 0, 0)); cle(g, "scale", t0 + 0.1, (1, 1, 1.4))
    cle(g, "location", t0, (x0 + 0.1, (-0.12, 0.0, 0.12)[k], 1.85))
    cle(g, "location", t0 + 0.6, (x0 + 0.35, (-0.5, 0.0, 0.5)[k] - 0.1, 1.35))
    cle(g, "scale", t0 + 0.55, (1, 1, 1.4)); cle(g, "scale", t0 + 0.65, (0, 0, 0))

# 2. les rondins (simulation simple : ils roulent a mi-vitesse, celui de l'arriere est reporte devant)
rondins = [cylindre("Rondin", (0, 0, 0), 0.15, 1.5, M["bois"], 20, axe="Y") for _ in range(4)]
xr = [1.2 + d for d in (-0.55, -0.18, 0.18, 0.55)]
ang = [0.0] * 4
saut = [None] * 4
for k, r_ in enumerate(rondins):
    pop(r_, t_rond + 0.05 * k - 0.1, 0.3, echelle=(1, 1, 1), t_fin=t_idee - 0.25)
    r_.rotation_mode = "XYZ"
fr0, fr1 = f(t_rond - 0.2), f(t_idee)
xprec = xV((fr0 - 1) / FPS)
for fr in range(fr0, fr1 + 1):
    t = (fr - 1) / FPS; xb = xV(t); dx = xb - xprec; xprec = xb
    for k in range(4):
        if saut[k] is None:
            xr[k] += dx / 2; ang[k] += (dx / 2) / 0.15
            if xr[k] < xb - 0.62 and t > t_porte1 - 0.3:
                saut[k] = (t, xr[k])
            z = 0.15
        if saut[k] is not None:
            ts, xs = saut[k]; u = (t - ts) / 0.5
            if u >= 1:
                xr[k] = xb + 0.66; saut[k] = None; z = 0.15
            else:
                xr[k] = xs + (xb + 0.66 - xs) * lisse_s(u); z = 0.15 + 0.9 * math.sin(math.pi * u)
        r_ = rondins[k]
        r_.location = (xr[k], 0, z); r_.keyframe_insert("location", frame=fr)
        r_.rotation_euler = (math.pi / 2, ang[k], 0); r_.keyframe_insert("rotation_euler", frame=fr)

# 3. la roue, l'essieu, le plateau : une charrette
for k, w in enumerate((RG, RD)):
    tw = (t_roue - 0.15, t_deux + 0.15)[k]
    for o in w["bois"] + [w["moyeu"]]:
        apparait(o, tw, 0.45)
for w in (AG, AD):
    for o in w["bois"] + [w["moyeu"]]:
        apparait(o, t_moteur + 0.05, 0.35)
apparait(axeAr, t_essieu, 0.35); apparait(axeAv, t_moteur + 0.05, 0.35)
halo = tore("Halo", 0.48, 0.02, M["halo"], RG["rot"], n=48, k=8)
apparait(halo, t_roue - 0.1, 0.4); disparait(halo, t_deux, 0.3)
nh = M["halo"].node_tree.nodes["Emission"].inputs[1]
nh.default_value = 0; nh.keyframe_insert("default_value", frame=f(t_roue - 0.1))
nh.default_value = 12; nh.keyframe_insert("default_value", frame=f(t_roue + 0.2))
nh.default_value = 0; nh.keyframe_insert("default_value", frame=f(t_deux))
apparait(plateau, t_plat - 0.1, 0.35)
apparait(brancards, t_char - 0.1, 0.35); disparait(brancards, t_moteur - 0.6, 0.25)
# la charrette s'allonge : essieu arriere recule, essieu avant apparait (moment du moteur, plan coupe)
t_m = t_moteur - 0.35
cle(essAr, "location", t_m - 0.01, (0, 0, 0), "CONSTANT"); cle(essAr, "location", t_m, (-1.3, 0, 0))
cle(plateau, "scale", t_m - 0.01, (1, 1, 1), "CONSTANT"); cle(plateau, "scale", t_m, (1.45, 1, 1))
for w in (AG, AD):
    w["piv"].scale = (1, 1, 1)
apparait(banc, t_m + 0.1, 0.35)
apparait(pilote, t_m + 0.3, 0.35)

# 4. vapeur
apparait(vapeur, t_vapeur - 0.15, 0.45); disparait(vapeur, t_petit - 0.4, 0.3)
for k in range(16):
    t0 = t_vapeur + 0.3 + k * 0.24
    if t0 > t_petit - 0.4:
        break
    p = sphere("Fumee", (0, 0, 0), 0.22, M["fumee"], 2)
    x0 = xV(t0) + 0.85
    cle(p, "location", t0, (x0, 0, 3.0))
    cle(p, "location", t0 + 1.6, (x0 - random.uniform(0.6, 1.4), random.uniform(-0.5, 0.5), 4.4 + random.uniform(0, 0.8)))
    cle(p, "scale", 0, (0, 0, 0)); cle(p, "scale", t0 - 0.01, (0, 0, 0)); cle(p, "scale", t0 + 0.3, (1.3, 1.3, 1.3))
    cle(p, "scale", t0 + 1.3, (2.6, 2.6, 2.6)); cle(p, "scale", t0 + 1.7, (0, 0, 0))

# 5. moteur a essence
apparait(moteur, t_essence - 0.1, 0.4)

# 6. ressorts, pneus, volant
for k, r_ in enumerate(ressorts):
    apparait(r_, t_ressort - 0.1 + 0.08 * k, 0.3)
for k, w in enumerate(ROUES):
    apparait(w["pneu"], t_pneu - 0.1 + 0.1 * k, 0.3)
    for o in w["bois"]:
        disparait(o, T("tires") + 0.05 * k, 0.2)
    for o in w["acier"]:
        apparait(o, T("tires") + 0.05 * k + 0.1, 0.3)
apparait(direction, t_volant - 0.15, 0.35)
for w in (AG, AD):
    p = w["piv"]
    cle(p, "rotation_euler", t_tourne, (0, 0, 0))
    cle(p, "rotation_euler", t_tourne + 0.25, (0, 0, R(22)))
    cle(p, "rotation_euler", t_tourne + 0.55, (0, 0, R(-22)))
    cle(p, "rotation_euler", t_pluie - 0.05, (0, 0, 0))
cle(volant, "rotation_euler", t_tourne, (0, R(-43), 0))
cle(volant, "rotation_euler", t_tourne + 0.25, (0, R(-43), R(60)))
cle(volant, "rotation_euler", t_tourne + 0.55, (0, R(-43), R(-60)))
cle(volant, "rotation_euler", t_pluie - 0.05, (0, R(-43), 0))

# 7. pluie (le ciel s'assombrit), le conducteur grelotte
t_p0, t_p1 = t_pluie - 0.1, t_toit + 0.3
pluie = vide("Pluie")
for i in range(260):
    x = XB + random.uniform(-5, 6); y = random.uniform(-4.5, 3.5)
    d = cylindre("Goutte", (x, y, 0), 0.007, 0.4, M["pluie"], 4, parent=pluie)
    ph0 = random.uniform(0, 0.4)
    d.location.z = 6.5; d.keyframe_insert("location", index=2, frame=1)
    d.location.z = 0.0; d.keyframe_insert("location", index=2, frame=1 + 10)
    for fc in _fcurves(d):
        if fc.data_path == "location":
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
            md = fc.modifiers.new("CYCLES")
            fc.keyframe_points[0].co.x += ph0 * 24; fc.keyframe_points[1].co.x += ph0 * 24
visible(pluie, t_p0, t_p1)
bg = bpy.context.scene.world.node_tree.nodes["Background"].inputs[1]
sun = sol.data
def lumiere(t, k_ciel, k_sol):
    pass
base_bg = bg.default_value; base_sun = sun.energy
def cle_lum(t, fac_bg, fac_sun):
    bg.default_value = base_bg * fac_bg; bg.keyframe_insert("default_value", frame=f(t))
    sun.energy = base_sun * fac_sun; sun.keyframe_insert("energy", frame=f(t))
cle_lum(0, 1, 1)
cle_lum(t_p0, 1, 1); cle_lum(t_p0 + 0.5, 0.45, 0.15)
cle_lum(t_p1 - 0.2, 0.45, 0.15); cle_lum(t_p1 + 0.6, 1, 1)
# nuit (phares)
cle_lum(t_phares - 0.1, 1, 1); cle_lum(t_phares + 0.25, 0.04, 0.0)
cle_lum(t_peint - 0.45, 0.04, 0.0); cle_lum(t_peint - 0.1, 1, 1)
for k in range(8):   # le conducteur grelotte
    t = t_tremp + k * 0.08
    cle(pilote, "location", t, tuple(POS_PIL + Vector((0, 0.02 if k % 2 else -0.02, 0))))
cle(pilote, "location", t_tremp + 0.7, tuple(POS_PIL))

# 8. carrosserie en acier : cage, panneaux soudes (etincelles), toit, portes, pare-brise
visible(cage, t_cadre - 0.15, T("Inside") - 0.0)
cle(cage, "scale", 0, (1, 1, 0)); cle(cage, "scale", t_cadre - 0.15, (1, 1, 0))
cle(cage, "scale", t_cadre + 0.45, (1, 1, 1), "BACK", "EASE_OUT")
ordre = [PANNEAUX[0]] + gardes[:2] + [cote_g, cote_d] + [o for o in PANNEAUX if o.name.startswith(("Arriere", "Coffre"))] + gardes[2:] + \
        [o for o in PANNEAUX if o.name.startswith("Marchepied")]
t_a, t_b = t_pan, T("together") + 0.5
for k, o in enumerate(ordre):
    t0 = t_a + (t_b - t_a) * k / (len(ordre) - 1)
    apparait(o, t0, 0.25)
    c = o.matrix_world.translation if False else None
    # gerbe d'etincelles au point de soudure (position locale du panneau dans V)
    lx, ly, lz = o.location
    for j in range(5):
        e = sphere("Etincelle", (0, 0, 0), 0.025, M["etincelle"], 1, parent=V)
        dx, dy, dz = random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6), random.uniform(0.2, 0.9)
        ts = t0 + 0.12
        cle(e, "location", ts, (lx, ly + (-0.1 if ly < 0 else 0.1), lz + 0.1))
        cle(e, "location", ts + 0.4, (lx + dx, ly + dy * 1.5 + (-0.3 if ly <= 0 else 0.3), lz + dz - 0.4))
        cle(e, "scale", 0, (0, 0, 0)); cle(e, "scale", ts - 0.01, (0, 0, 0)); cle(e, "scale", ts + 0.03, (1, 1, 1))
        cle(e, "scale", ts + 0.4, (0.3, 0.3, 0.3)); cle(e, "scale", ts + 0.45, (0, 0, 0))
apparait(calandre, t_b - 0.2, 0.3)
for o in pare_chocs:
    apparait(o, t_b - 0.1, 0.3)
apparait(toit, t_toit - 0.1, 0.35)
for cote, ch in portes:
    apparait(ch, t_portes - 0.1, 0.3)
    cle(ch, "rotation_euler", 0, (0, 0, cote * R(-70))); cle(ch, "rotation_euler", t_portes + 0.25, (0, 0, cote * R(-70)))
    cle(ch, "rotation_euler", t_portes + 0.55, (0, 0, 0), "QUAD", "EASE_IN")
apparait(vitres, t_pb - 0.1, 0.35)
for ph_, sp in phares:
    apparait(ph_, t_b, 0.3)

# 9. interieur (coupe) : le cote camera, le toit et les vitres s'effacent ; banc + conducteur remplaces par des sieges
t_i0, t_i1 = t_int - 0.05, t_phares - 0.05
coupe = [cote_g, portes[0][1], toit, vitres]
for o in coupe:
    for oo in [o] + list(o.children_recursive):
        oo.hide_render = False; oo.keyframe_insert("hide_render", frame=1)
        oo.keyframe_insert("hide_render", frame=f(t_i0))
        oo.hide_render = True; oo.keyframe_insert("hide_render", frame=f(t_i0) + 1)
        oo.hide_render = False; oo.keyframe_insert("hide_render", frame=f(t_i1))
        constant(oo, "hide_render")
disparait(pilote, t_i0 + 0.1, 0.2); disparait(banc, t_i0 + 0.15, 0.2)
for k, sg in enumerate(sieges):
    apparait(sg, t_sieges + 0.12 * k, 0.3)
for k, c_ in enumerate(ceintures):
    visible(c_, t_cein + 0.1 * k)
lum = bpy.data.lights.new("LumInt", "AREA"); lum.size = 2.5; lum.energy = 0
lo_ = bpy.data.objects.new("LumInt", lum); col().objects.link(lo_); lo_.parent = V; lo_.location = (-0.6, -0.5, 3.2)
lum.keyframe_insert("energy", frame=f(t_i0)); lum.energy = 250; lum.keyframe_insert("energy", frame=f(t_i0) + 1)
lum.keyframe_insert("energy", frame=f(t_i1)); lum.energy = 0; lum.keyframe_insert("energy", frame=f(t_i1) + 1)

nv = MV["vitre_nuit"].node_tree.nodes["Emission"].inputs[1]
nv.default_value = 0; nv.keyframe_insert("default_value", frame=f(t_phares - 0.1))
nv.default_value = 4; nv.keyframe_insert("default_value", frame=f(t_phares + 0.25)); nv.keyframe_insert("default_value", frame=f(t_peint - 0.45))
nv.default_value = 0; nv.keyframe_insert("default_value", frame=f(t_peint - 0.1))
# 10. phares
for ph_, sp in phares:
    sp.energy = 0; sp.keyframe_insert("energy", frame=f(t_phares + 0.1))
    sp.energy = 900; sp.keyframe_insert("energy", frame=f(t_phares + 0.3))
    sp.keyframe_insert("energy", frame=f(t_peint - 0.3)); sp.energy = 0; sp.keyframe_insert("energy", frame=f(t_peint))
ne = phare_m.node_tree.nodes["Emission"].inputs[1]
ne.keyframe_insert("default_value", frame=f(t_phares + 0.1)); ne.default_value = 40
ne.keyframe_insert("default_value", frame=f(t_phares + 0.3)); ne.keyframe_insert("default_value", frame=f(t_peint - 0.3))
ne.default_value = 3; ne.keyframe_insert("default_value", frame=f(t_peint))

# 11. peinture : balayage de l'avant (x = XB+2.4) vers l'arriere
for m in PEINTURES:
    cle_valeur(m, "seuil", t_peint - 0.05, XB + 2.45); cle_valeur(m, "seuil", T("paint") + 0.5, XB - 2.5)
    cle_valeur(m, "eclat", t_peint - 0.1, 0.0); cle_valeur(m, "eclat", t_peint + 0.05, 5.0)
    cle_valeur(m, "eclat", T("paint") + 0.4, 5.0); cle_valeur(m, "eclat", T("paint") + 0.6, 0.0)

# ------------------------------------------------------------------ cles image par image : vehicule, roues, marcheur, camera
t_fin_m = t_moteur - 0.35
visible(marcheur, t_bloc, t_fin_m)
def cam_at(t):
    x = xV(t)
    if t < t_bloc:
        a = R(-60) + 0.12 * t
        return (8.5 * math.cos(a), 8.5 * math.sin(a), 3.0 - 0.1 * t), (0, 0, 0.9), 30
    if t < t_rond:
        u = (t - t_bloc) / (t_rond - t_bloc)
        return (x + 5.0 - 0.6 * u, -6.8 + 0.5 * u, 2.3), (x + 1.0, 0, 0.75), 30
    if t < t_idee:
        return (x + 2.4, -4.6, 1.3), (x + 0.3, 0, 0.45), 30
    if t < t_deux - 0.35:
        u = (t - t_idee) / (t_deux - 0.35 - t_idee)
        return (x + 1.2 - 0.3 * u, -3.4 + 0.2 * u, 0.9), (x, -0.8, 0.5), 32
    if t < t_pousse0:
        u = (t - t_deux + 0.35) / (t_pousse0 - t_deux + 0.35)
        return (x + 3.6 + 0.5 * u, -5.6 - 0.5 * u, 2.4), (x, 0, 0.75), 30
    if t < t_m:
        return (x + 2.6, -5.8, 1.7), (x - 0.4, 0, 0.8), 30
    if t < t_petit - 0.45:
        return (x + 4.6, -6.4, 2.8), (x + 0.2, 0, 1.4), 30
    if t < t_vite:
        return (x + 3.4, -4.4, 1.7), (x + 0.5, 0, 0.9), 30
    if t < t_ressort - 0.75:
        return (x + 3.6, -7.0, 1.3), (x + 0.3, 0, 0.8), 30
    if t < t_volant - 0.6:
        u = (t - t_ressort + 0.75) / (t_volant - 0.6 - t_ressort + 0.75)
        return (XB + 2.9 - 0.4 * u, -3.5, 0.85), (XB + 0.4, -0.6, 0.5), 30
    if t < t_pluie - 0.1:
        return (XB + 1.9, -2.4, 2.25), (XB - 0.1, 0.3, 1.25), 30
    if t < t_acier - 0.45:
        return (XB + 4.2, -6.0, 2.5), (XB, 0, 1.2), 30
    if t < t_portes - 0.5:
        u = (t - t_acier + 0.45) / (t_portes - 0.5 - t_acier + 0.45)
        return (XB + 5.2 - 1.2 * u, -7.2 + 0.2 * u, 3.0 - 0.4 * u), (XB, 0, 1.05), 30
    if t < t_i0:
        return (XB + 4.6, -5.6, 2.0), (XB - 0.1, 0, 1.2), 30
    if t < t_i1:
        u = (t - t_i0) / (t_i1 - t_i0)
        return (XB + 0.3 - 0.6 * u, -3.1, 3.4), (XB - 0.7 - 0.2 * u, 0.15, 0.95), 24
    if t < t_peint - 0.2:
        return (XB + 6.8, -2.6, 1.25), (XB + 1.0, 0, 1.0), 30
    if t < t_route + 0.1:
        u = (t - t_peint + 0.2) / (t_route + 0.3 - t_peint)
        return (XB + 3.4 - 1.0 * u, -7.4 + 0.3 * u, 2.0), (XB, 0, 1.0), 30
    return (XB + 24, -6.5, 1.2), (x + 1.0, 0, 0.9), 34

for fr in range(1, f(DUREE) + 1):
    t = (fr - 1) / FPS
    x = xV(t)
    V.location = (x, 0, zV(t)); V.keyframe_insert("location", frame=fr)
    V.rotation_euler = (0, tangage(t), 0); V.keyframe_insert("rotation_euler", frame=fr)
    a = x / R_BOIS
    for w in ROUES:
        w["rot"].rotation_euler = (0, a, 0); w["rot"].keyframe_insert("rotation_euler", frame=fr)
    # conducteur : petit saut sur la bosse
    if t_m <= t <= t_i0 + 0.3:
        dz = 0.25 * math.sin(math.pi * (t - t_bosse - 0.08) / 0.4) if t_bosse + 0.08 <= t <= t_bosse + 0.48 else 0.0
        if not (t_tremp <= t <= t_tremp + 0.7):
            pilote.location = POS_PIL + Vector((0, 0, dz)); pilote.keyframe_insert("location", frame=fr)
    # inventeur : devant (il tire) puis a cote (il admire), puis derriere (il pousse)
    if t_bloc - 0.1 <= t <= t_fin_m + 0.1:
        if t < t_idee:
            pos, rz = (x + 1.95, 0, 0), 0.0
            pose = HU.marche(x / 0.55 * math.pi, 0.55, base=HU.POSES["tire"]) if t >= t_tire else HU.POSES["tire"]
        elif t < t_pousse0:
            pos, rz = (x + 0.3, 1.8, 0), R(-110)
            pose = HU.POSES["admire"]
        else:
            pos, rz = (x - 1.78, 0, 0), 0.0
            pose = HU.marche(x / 0.55 * math.pi, 0.6, base=HU.POSES["pousse"]) if t > T("push") - 0.3 else HU.POSES["pousse"]
        marcheur.location = pos; marcheur.rotation_euler = (0, 0, rz)
        inventeur.poser(pose)
        marcheur.location.z = pos[2] - inventeur.au_sol()
        marcheur.keyframe_insert("location", frame=fr); marcheur.keyframe_insert("rotation_euler", frame=fr)
        inventeur.cle(fr)
    p, v, lens = cam_at(t)
    cam.location = p; cam.keyframe_insert("location", frame=fr)
    cvise.location = v; cvise.keyframe_insert("location", frame=fr)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=fr)
for ob in (cam, cvise):
    constant(ob, "location")
for fc in _fcurves(cam.data):
    for k in fc.keyframe_points:
        k.interpolation = "CONSTANT"
for fc in []:
    for k in fc.keyframe_points:
        k.interpolation = "CONSTANT"

rendu(s, samples=12)
# version 45 s : tout le film accelere (facteur 300/228 = 1,316)
if os.environ.get("ACCEL") == "1":
    s.render.frame_map_old, s.render.frame_map_new = 300, 228
lancer(s, os.path.join(ICI, "frames"))

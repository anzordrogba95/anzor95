"""Video 'La tour Eiffel' : un probleme, une amelioration, jusqu'a la vraie tour.
python scene_eiffel.py --test 1,5,9 [--out DIR]   |   --range a:b"""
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
    realiste.HDRI = "kloofendal_48d_partly_cloudy_puresky"

s = init(DUREE, graine=5)
random.seed(5)
P = lambda k: W("problem", k)
SO = lambda k: Wc("So", k)

def pbr(nom, tex, taille, rgb=(0.3, 0.3, 0.3), relief=0.4, clair=1.0, teinte=None, ft=0.0, metal=0.0):
    m = mat(nom, rgb, 0.7, metal=metal)
    if REAL:
        realiste._pbr(m, tex, taille, teinte=teinte, force_teinte=ft, relief=relief, clair=clair)
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = metal
    return m

def cle_emission(m, t, v):
    n = next(n for n in m.node_tree.nodes if n.type == "EMISSION")
    n.inputs[1].default_value = v; n.inputs[1].keyframe_insert("default_value", frame=f(t))

M = dict(
    herbe=pbr("PelouseCM", "leafy_grass", 2.0, (0.2, 0.4, 0.1), 0.3, teinte=(0.35, 0.75, 0.2), ft=0.85, clair=0.8),
    allee=pbr("Allee", "brown_mud_rocks_01", 4.0, (0.55, 0.48, 0.38), 0.3, clair=1.25),
    pierre=pbr("PierreTour", "castle_brick_07", 3.0, (0.6, 0.55, 0.45), 0.6, clair=1.1),
    fonte=pbr("FonteColonne", "rusty_metal_02", 6.0, (0.2, 0.2, 0.2), 0.3, clair=0.45, teinte=(0.3, 0.3, 0.33), ft=0.7, metal=0.5),
    socle=pbr("SocleTour", "concrete_wall_008", 3.0, (0.6, 0.58, 0.52), 0.3),
    facade=pbr("Facade", "beige_wall_001", 6.0, (0.8, 0.75, 0.62), 0.2),
    toit=mat("ToitZinc", (0.32, 0.36, 0.4), 0.45, metal=0.6),
    eau=mat("SeineEau", (0.05, 0.12, 0.13), 0.05),
    noir=mat("NoirFissure", (0.02, 0.02, 0.02), 0.9),
    acier=mat("AcierVerin", (0.75, 0.76, 0.78), 0.2, metal=1.0),
    jaune=mat("JauneGrue", (0.85, 0.6, 0.08), 0.5),
    rouge=mat_emission("RougeAlerte", (1.0, 0.05, 0.02), 0.0),
    vert=mat_emission("VertOk", (0.1, 1.0, 0.2), 0.0),
    rivet=mat_emission("RivetChaud", (1.0, 0.3, 0.03), 0.0),
    vent=mat_emission("Vent", (0.85, 0.92, 1.0), 0.0),
    pluie=mat("Pluie", (0.75, 0.8, 0.85), 0.1, alpha=0.35),
    poussiere=mat("Poussiere", (0.55, 0.5, 0.42), 1.0),
)

# ------------------------------------------------------------------ materiau de la tour : croissance, rouille, peinture
def mat_tour():
    m = bpy.data.materials.new("FerTour"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled")
    tr = N.new("ShaderNodeBsdfTransparent"); mixs = N.new("ShaderNodeMixShader")
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    vals = {}
    for nom, v in (("Croissance", 1e4), ("Rouille", 0.0), ("Peinture", 1e4)):
        n = N.new("ShaderNodeValue"); n.name = nom; n.outputs[0].default_value = v; vals[nom] = n
    lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"
    L.new(sep.outputs["Z"], lt.inputs[0]); L.new(vals["Croissance"].outputs[0], lt.inputs[1])
    L.new(lt.outputs[0], mixs.inputs[0]); L.new(tr.outputs[0], mixs.inputs[1]); L.new(b.outputs[0], mixs.inputs[2])
    L.new(mixs.outputs[0], out.inputs["Surface"])
    # couleurs
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 8
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    peint = N.new("ShaderNodeMix"); peint.data_type = "RGBA"; peint.blend_type = "MULTIPLY"; peint.inputs[0].default_value = 0.35
    peint.inputs[6].default_value = (0.36, 0.25, 0.17, 1); L.new(nz.outputs["Color"], peint.inputs[7])
    rouil = N.new("ShaderNodeMix"); rouil.data_type = "RGBA"; rouil.blend_type = "MULTIPLY"; rouil.inputs[0].default_value = 0.6
    rouil.inputs[6].default_value = (0.55, 0.2, 0.05, 1); L.new(nz.outputs["Color"], rouil.inputs[7])
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"
    L.new(sep.outputs["Z"], gt.inputs[0]); L.new(vals["Peinture"].outputs[0], gt.inputs[1])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
    L.new(gt.outputs[0], mu.inputs[0]); L.new(vals["Rouille"].outputs[0], mu.inputs[1])
    fin = N.new("ShaderNodeMix"); fin.data_type = "RGBA"
    L.new(mu.outputs[0], fin.inputs[0]); L.new(peint.outputs[2], fin.inputs[6]); L.new(rouil.outputs[2], fin.inputs[7])
    L.new(fin.outputs[2], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.35; b.inputs["Roughness"].default_value = 0.55
    rr = N.new("ShaderNodeMath"); rr.operation = "MULTIPLY_ADD"
    L.new(mu.outputs[0], rr.inputs[0]); rr.inputs[1].default_value = 0.35; rr.inputs[2].default_value = 0.5
    L.new(rr.outputs[0], b.inputs["Roughness"])
    return m
MT = mat_tour()
def val(nom, t, v, interp=None):
    n = MT.node_tree.nodes[nom]; n.outputs[0].default_value = v
    n.outputs[0].keyframe_insert("default_value", frame=f(t))
    for fc in _fcurves(MT.node_tree):
        if nom not in fc.data_path: continue
        for k in fc.keyframe_points:
            if int(round(k.co.x)) == f(t): k.interpolation = interp or "BEZIER"

# ------------------------------------------------------------------ decor : Champ-de-Mars, Seine, immeubles
boite("Sol", -3000, 3000, -3000, 3000, -0.6, -0.1, M["herbe"])
boite("Pelouse", -90, 90, -900, -75, -0.1, 0.02, M["herbe"])
for x in (-110, 110):
    boite(f"AlleeL{x}", x - 18, x + 18, -900, 75, -0.1, 0.03, M["allee"])
boite("Esplanade", -110, 110, -75, 75, -0.1, 0.04, M["allee"])
boite("Seine", -3000, 3000, 160, 300, -0.4, -0.05, M["eau"])
random.seed(9)
def ilot(x0, x1, y0, y1):
    h = random.uniform(18, 26)
    boite(f"Imm{x0:.0f}_{y0:.0f}", x0, x1, y0, y1, 0, h, M["facade"])
    prisme(f"Toit{x0:.0f}_{y0:.0f}", [(y0, h), (y1, h), ((y0 + y1) / 2 + 0.01, h + 7)], x0, x1, M["toit"]) if False else \
        boite(f"Toit{x0:.0f}_{y0:.0f}", x0 + 1, x1 - 1, y0 + 1, y1 - 1, h, h + 5, M["toit"])
for i in range(-14, 15):
    for j in range(-14, 6):
        cx, cy = i * 70, j * 70 - 40
        if abs(cx) < 200 and cy < 120: continue           # Champ-de-Mars
        if 120 < cy < 340: continue                        # Seine et quais
        if random.random() < 0.15: continue
        ilot(cx - 28, cx + 28, cy - 28, cy + 28)
if REAL:
    for y in range(-860, 60, 22):
        for x in (-140, -82, 82, 140):
            realiste.arbre_reel((x + random.uniform(-2, 2), y, 0), h=random.uniform(11, 15))

# ------------------------------------------------------------------ geometrie de la tour
def w_(z):   # demi-largeur exterieure
    return 62.5 * math.exp(-z / 95.0) + 0.0
def l_(z):   # largeur d'une jambe (jusqu'a la fusion a 115 m)
    return 24 + (w_(115) - 24) * z / 115

def colonne(segs, niveaux, centre, demi, rc=0.45, rb=0.22, faces=4):
    """colonne en treillis : 4 membrures + anneaux + croix de St-Andre sur chaque face"""
    pts = []
    for z in niveaux:
        cx, cy = centre(z); d = demi(z)
        pts.append([(cx - d, cy - d, z), (cx + d, cy - d, z), (cx + d, cy + d, z), (cx - d, cy + d, z)])
    for a, b in zip(pts[:-1], pts[1:]):
        for k in range(4):
            j = (k + 1) % 4
            segs[0].append((a[k], b[k]))                    # membrures
            segs[1].append((b[k], b[j]))                    # anneau
            segs[1].append((a[k], b[j])); segs[1].append((a[j], b[k]))   # croix
    for k in range(4):
        segs[1].append((pts[0][k], pts[0][(k + 1) % 4]))

def tour_objet(nom, segs, parent=None):
    o1 = barres(nom + "Membr", segs[0], 0.55, MT, 6, parent=parent)
    o2 = barres(nom + "Treil", segs[1], 0.22, MT, 4, parent=parent)
    return [o1, o2]

def niveaux(z0, z1, pas):
    n = max(1, int(round((z1 - z0) / pas)))
    return [z0 + (z1 - z0) * i / n for i in range(n + 1)]

# --- la vraie tour : 4 jambes (0-57), puis jambes jusqu'a 115, fut jusqu'a 276, campanile
eiffel = vide("Eiffel")
JAMBES = []
SIGNES = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
for i, (sx, sy) in enumerate(SIGNES):
    seg_b = ([], []); seg_h = ([], [])
    cen = lambda z, sx=sx, sy=sy: (sx * (w_(z) - l_(z) / 2), sy * (w_(z) - l_(z) / 2))
    dem = lambda z: l_(z) / 2
    colonne(seg_b, niveaux(0, 57, 6.5), cen, dem)
    colonne(seg_h, niveaux(57, 115, 7.0), cen, dem)
    jb = vide(f"JambeBas{i}", (0, 0, 0), eiffel)
    tour_objet(f"JambeB{i}", seg_b, jb)
    # semelle en pierre
    c0 = cen(0); d0 = dem(0)
    boite(f"Semelle{i}", c0[0] - d0 - 2, c0[0] + d0 + 2, c0[1] - d0 - 2, c0[1] + d0 + 2, -0.5, 1.5, M["socle"], parent=jb)
    jh = vide(f"JambeHaut{i}", (0, 0, 0), eiffel)
    tour_objet(f"JambeH{i}", seg_h, jh)
    JAMBES.append((jb, jh))
haut = vide("Fut", (0, 0, 0), eiffel)
seg = ([], [])
colonne(seg, niveaux(115, 276, 8.0), lambda z: (0, 0), lambda z: max(w_(z), 6.0))
colonne(seg, niveaux(276, 300, 6.0), lambda z: (0, 0), lambda z: 6.0 - 3.5 * (z - 276) / 24)
tour_objet("Fut", seg, haut)
cylindre("Antenne", (0, 0, 312), 0.5, 24, MT, 8, parent=haut)
# plateformes
def plateforme(nom, z, de, di, ep, parent):
    for (a, b, c, d) in ((-de, de, -de, -di), (-de, de, di, de), (-de, -di, -di, di), (di, de, -di, di)):
        boite(nom + f"{a}{c}", a, b, c, d, z, z + ep, MT, parent=parent)
    # garde-corps
    for k in range(4):
        pass
pl1 = vide("Plateforme1", (0, 0, 0), eiffel); plateforme("P1", 57, w_(57) + 3, w_(57) - 9, 4.0, pl1)
pl2 = vide("Plateforme2", (0, 0, 0), haut); plateforme("P2", 115, w_(115) + 2.5, w_(115) - 6, 3.0, pl2)
boite("P3", -9, 9, -9, 9, 276, 280, MT, parent=haut)
boite("P3Cabine", -6, 6, -6, 6, 280, 285, MT, parent=haut)
# arches decoratives sous le 1er etage
arch = ([], [])
for k in range(4):
    pts = []
    for u in [i / 24 for i in range(25)]:
        x = -1 + 2 * u
        z = 39 + 16 * math.sqrt(max(0.0, 1 - x * x))
        zz = z
        xx = x * (w_(zz) - l_(zz) + 1)
        yy = -(w_(zz) - 1.5)
        p = Vector((xx, yy, zz))
        pts.append(Matrix.Rotation(k * math.pi / 2, 3, "Z") @ p)
    for a, b in zip(pts[:-1], pts[1:]): arch[0].append((tuple(a), tuple(b)))
tour_objet("Arches", arch, pl1)

# ------------------------------------------------------------------ eclairage : soleil + ciel
sol_ = bpy.data.lights.new("Soleil", "SUN"); sol_.energy = 3.2; sol_.angle = R(1.5); sol_.color = (1.0, 0.96, 0.9)
soleil_o = bpy.data.objects.new("Soleil", sol_); col().objects.link(soleil_o); soleil_o.rotation_euler = (R(42), R(-25), R(-40))

# ==================================================================== ETAPES
# 1. tour de pierre (obelisque de 300 m)
t_stone = W("stone"); tc = W("crushed")
pierre = vide("TourPierre")
me = bpy.data.meshes.new("Obelisque"); bm = bmesh.new()
prof = [(0, 34), (40, 26), (120, 17), (220, 10), (290, 5), (300, 0.5)]
anneaux = [[bm.verts.new((d * sx, d * sy, z)) for sx, sy in SIGNES] for z, d in prof]
for a, b in zip(anneaux[:-1], anneaux[1:]):
    for k in range(4): bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
bm.faces.new(anneaux[-1]); bm.to_mesh(me); bm.free()
nouveau("Obelisque", me, M["pierre"], pierre)
pop(pierre, 0.0, 0.01)
# fissures a la base
fiss = vide("Fissures")
for k in range(14):
    z0 = random.uniform(1, 18); x0 = random.uniform(-20, 20)
    pts = [(x0, -34 + 6.0 * z0 / 40 - 0.3, z0)]
    for j in range(5):
        x0 += random.uniform(-2.5, 2.5); z0 += random.uniform(2, 5)
        pts.append((x0, -34 + 8.0 * z0 / 40 - 0.3, z0))
    courbe(f"Fissure{k}", pts, 0.18, M["noir"], parent=fiss)
cle(fiss, "scale", 0, (1, 1, 0)); cle(fiss, "scale", tc - 0.2, (1, 1, 0)); cle(fiss, "scale", tc + 1.2, (1, 1, 1))
cle(pierre, "location", tc, (0, 0, 0)); cle(pierre, "location", tc + 2.0, (0, 0, -14), "QUAD", "EASE_IN")
cle(fiss, "location", tc, (0, 0, 0)); cle(fiss, "location", tc + 2.0, (0, 0, -14), "QUAD", "EASE_IN")
visible(pierre, 0, SO(1)); visible(fiss, tc - 0.3, SO(1))
def poussiere(nom, centre, r, t0, n=40, h=12):
    for i in range(n):
        a = random.uniform(0, TAU); rr = r * random.uniform(0.9, 1.15)
        p0 = Vector((centre[0] + rr * math.cos(a), centre[1] + rr * math.sin(a), 0.5))
        sp = sphere(f"{nom}{i}", tuple(p0), random.uniform(0.5, 1.2), M["poussiere"], 2)
        p1 = p0 + Vector((math.cos(a), math.sin(a), 0)) * random.uniform(8, 20) + Vector((0, 0, random.uniform(2, h)))
        cle(sp, "location", t0, tuple(p0)); cle(sp, "location", t0 + 2.5, tuple(p1), "QUAD", "EASE_OUT")
        cle(sp, "scale", 0, (0, 0, 0)); cle(sp, "scale", t0 - 0.01, (0, 0, 0)); cle(sp, "scale", t0 + 0.6, (1, 1, 1))
        cle(sp, "scale", t0 + 2.5, (1.6, 1.6, 1.6)); cle(sp, "scale", t0 + 3.2, (0, 0, 0))


# 2. colonne de fer pleine
t_iron = SO(1); tsink = W("sink")
colf = cylindre("ColonneFer", (0, 0, 150), 16, 300, M["fonte"], 48)
pop(colf, t_iron + 0.1, 0.5)
cle(colf, "location", tsink - 0.2, (0, 0, 150)); cle(colf, "location", tsink + 1.8, (0, 0, 132), "QUAD", "EASE_IN")
visible(colf, t_iron, SO(2))
anneau_ = cylindre("Affaissement", (0, 0, 0.06), 24, 0.1, M["noir"], 48)
cle(anneau_, "scale", tsink - 0.2, (0.6, 0.6, 1)); cle(anneau_, "scale", tsink + 1.8, (1.15, 1.15, 1))
visible(anneau_, tsink - 0.2, SO(2))


# 3. treillis droit (etroit), il plie et casse dans le vent
t_hol = SO(2); twind = W("wind"); tsnap = W("snap")
droit_bas = vide("DroitBas"); droit_haut = vide("DroitHaut", (9, 0, 110))
seg = ([], []); colonne(seg, niveaux(0, 110, 8), lambda z: (0, 0), lambda z: 9.0)
tour_objet("DroitB", seg, droit_bas)
seg = ([], []); colonne(seg, niveaux(110, 300, 8), lambda z: (-9, 0), lambda z: 9.0 - 3 * max(0, z - 270) / 30)
for o in tour_objet("DroitH", seg, droit_haut):
    o.location = (0, 0, -110)
for o in (droit_bas, droit_haut):
    visible(o, t_hol, SO(3))
droit_haut.rotation_mode = "XYZ"
cle(droit_haut, "rotation_euler", twind, (0, 0, 0)); cle(droit_haut, "rotation_euler", tsnap - 0.3, (0, R(4), 0))
cle(droit_haut, "rotation_euler", tsnap + 1.8, (0, R(62), 0), "QUAD", "EASE_IN")
# croissance du treillis (de bas en haut)
val("Croissance", 0, 1e4)
val("Croissance", t_hol - 0.01, -1, "CONSTANT"); val("Croissance", t_hol + 0.05, 0)
val("Croissance", W("air") - 0.2, 330)
# lignes de vent
def vents(nom, t0, t1, zmin, zmax, n=26):
    for i in range(n):
        z = random.uniform(zmin, zmax); y = random.uniform(-60, 40)
        L = random.uniform(30, 70)
        pts = [(-L / 2 + L * u / 8, y, z + 2.5 * math.sin(u * 0.8)) for u in range(9)]
        c = courbe(f"{nom}{i}", pts, 0.35, M["vent"])
        per = random.uniform(1.2, 1.8); off = random.uniform(0, per)
        tt = t0 - off
        while tt < t1:
            cle(c, "location", tt, (-160, 0, 0), "LINEAR"); cle(c, "location", tt + per, (160, 0, 0), "LINEAR")
            tt += per
        visible(c, t0, t1)
vents("VentA", twind, SO(3) + 0.5, 140, 290)
cle_emission(M["vent"], 0, 0); cle_emission(M["vent"], twind - 0.1, 0); cle_emission(M["vent"], twind + 0.4, 2.5)
cle_emission(M["vent"], W("curve") + 2.5, 2.5); cle_emission(M["vent"], W("curve") + 3.0, 0)
vents("VentB", W("curve") - 0.3, W("curve") + 3.0, 60, 290)

# 4. la vraie forme : quatre jambes courbes
t_leg = SO(3)
visible(eiffel, t_leg)
val("Croissance", t_leg - 0.01, -1, "CONSTANT"); val("Croissance", t_leg + 0.05, 0)
val("Croissance", W("curve") - 0.3, 330)

# 5. probleme : les 4 jambes construites separement ne se rejoignent pas
tp4 = P(4); tsep = W("separately"); tmeet = W("meet")
val("Croissance", tp4 - 0.05, 330, "CONSTANT"); val("Croissance", tp4, 0)
val("Croissance", tsep + 1.5, 55)
jb3 = JAMBES[2][0]
cle(jb3, "location", tsep, (0, 0, 0)); cle(jb3, "location", tsep + 1.5, (0, 0, -2.5))
# poutre du 1er etage (rejoint 3 jambes, la 4e est trop basse)
alerte = vide("Ecart")
for k, (a, b) in enumerate((((w_(55) - 2, 0, 55), (w_(55) - 2, w_(55) - 6, 55)), ((0, w_(55) - 2, 55), (w_(55) - 6, w_(55) - 2, 55)))):
    barres(f"Poutre1e{k}", [(a, b)], 0.9, MT, 6, parent=alerte)
halo = sphere("HaloEcart", (w_(55) - l_(55) / 2 - 3, w_(55) - l_(55) / 2 - 3, 54.5), 5.0, M["rouge"], 3)
cle_emission(M["rouge"], 0, 0); cle_emission(M["rouge"], tmeet - 0.2, 0); cle_emission(M["rouge"], tmeet + 0.2, 1.5)
cle_emission(M["rouge"], W("millimeter") + 0.5, 1.5); cle_emission(M["rouge"], W("millimeter") + 0.9, 0)
visible(halo, tmeet - 0.3, W("millimeter") + 0.95)
visible(alerte, tsep + 1.0, W("perfectly") + 1.2)
pl1.hide_render = False
visible(pl1, t_leg, tp4); visible(haut, t_leg, tp4)
for jb, jh in JAMBES: visible(jh, t_leg, tp4)

# 6. verins hydrauliques sous chaque jambe
ts5 = SO(4); thyd = W("hydraulic")
c3 = (w_(0) - l_(0) / 2, w_(0) - l_(0) / 2)
verins = []
for k, (dx, dy) in enumerate(((14, 14), (14, -10), (-10, 14), (-14, -14))):
    v = vide(f"Verin{k}", (c3[0] + dx, c3[1] + dy, 0.0))
    cylindre(f"VerinCorps{k}", (0, 0, 0.9), 1.1, 1.8, M["jaune"], 24, parent=v)
    tige = cylindre(f"VerinTige{k}", (0, 0, 1.6), 0.6, 1.6, M["acier"], 20, parent=v)
    cle(tige, "location", W("millimeter") - 0.2, (0, 0, 1.0)); cle(tige, "location", W("perfectly") + 0.2, (0, 0, 2.4), "SINE", "EASE_IN_OUT")
    pop(v, thyd + 0.15 * k, 0.4)
    visible(v, thyd - 0.1, P(5))
cle(jb3, "location", W("millimeter") - 0.2, (0, 0, -2.5)); cle(jb3, "location", W("perfectly") + 0.2, (0, 0, 0), "SINE", "EASE_IN_OUT")
vert = sphere("HaloOk", (w_(55) - l_(55) / 2 - 3, w_(55) - l_(55) / 2 - 3, 55.5), 5.0, M["vert"], 3)
cle_emission(M["vert"], 0, 0); cle_emission(M["vert"], W("perfectly"), 0); cle_emission(M["vert"], W("perfectly") + 0.3, 1.5)
cle_emission(M["vert"], P(5) - 0.3, 1.5); cle_emission(M["vert"], P(5), 0)
visible(vert, W("perfectly") - 0.1, P(5) + 0.1)

# 7. probleme : monter les poutres a 300 m -> 8. grues qui grimpent
tp5 = P(5); ts6 = SO(5); tclimb = W("climb")
visible(pl1, tp5 - 0.1)
for jb, jh in JAMBES: visible(jh, tp5 - 0.1)
visible(haut, tp5 - 0.1)
val("Croissance", tp5 - 0.05, 55, "CONSTANT"); val("Croissance", tp5 + 0.3, 62)
val("Croissance", ts6 + 0.5, 62); val("Croissance", P(6) - 0.3, 300)
val("Croissance", P(6), 330)
poutre_sol = barres("PoutreSol", [((-22, -80, 1.2), (12, -80, 1.2))], 0.9, MT, 6)
visible(poutre_sol, tp5 - 0.1, ts6 + 0.2)
# grues : montent avec la croissance (interieur de chaque jambe)
for k, (sx, sy) in enumerate(SIGNES):
    g = vide(f"Grue{k}")
    biseau = None
    boite(f"GrueCabine{k}", -2, 2, -2, 2, 0, 3, M["jaune"], parent=g)
    barres(f"GrueFleche{k}", [((0, 0, 3), (-sx * 9, -sy * 9, 7)), ((0, 0, 3), (0, 0, 9)), ((0, 0, 9), (-sx * 9, -sy * 9, 7))], 0.35, M["jaune"], 4, parent=g)
    barres(f"GrueCable{k}", [((-sx * 9, -sy * 9, 7), (-sx * 9, -sy * 9, 0.5))], 0.08, M["noir"], 4, parent=g)
    boite(f"GrueCharge{k}", -sx * 9 - 3, -sx * 9 + 3, -sy * 9 - 0.6, -sy * 9 + 0.6, -0.5, 0.5, MT, parent=g)
    def pos(z, sx=sx, sy=sy):
        d = w_(z) - l_(z) + 1.0 if z < 115 else w_(z) * 0.4
        return (sx * max(d, 3), sy * max(d, 3), z - 8)
    zs = [(ts6 + 0.5, 62), (P(6) - 0.3, 290)]
    for tt, z in zs:
        cle(g, "location", tt, pos(z))
    for j in range(1, 8):
        tt = zs[0][0] + (zs[1][0] - zs[0][0]) * j / 8; z = 62 + (290 - 62) * j / 8
        cle(g, "location", tt, pos(z))
    visible(g, ts6 + 0.2, P(6) + 0.2)

# 9. 18 000 pieces : rivets chauffes au rouge (gros plan sur un noeud d'assemblage)
tp6 = P(6); ts7 = SO(6); triv = W("rivets"); tcool = W("cool")
JX, JY, JZ = -(w_(20) - 1.0), -(w_(20) - 1.0), 20.0
noeud = vide("Noeud", (JX, JY, JZ))
gousset = boite("Gousset", -1.6, 1.6, -0.06, 0.06, -1.6, 1.6, MT, parent=noeud)
noeud.rotation_euler = (0, 0, R(45))
for k, (a, b) in enumerate((((-6, 0, -6), (0, 0, 0)), ((6, 0, -6), (0, 0, 0)), ((0, 0, 0), (0, 0, 6)), ((-6, 0, 0), (6, 0, 0)))):
    pv = vide(f"PieceVol{k}", (0, 0, 0), noeud)
    barres(f"Piece{k}", [(a, b)], 0.35, MT, 6, parent=pv)
    off = Vector(a) * 0.0 + Vector((random.uniform(-3, 3), -6, random.uniform(-3, 3)))
    cle(pv, "location", tp6 + 0.6 + 0.4 * k, tuple(off)); cle(pv, "location", tp6 + 1.4 + 0.4 * k, (0, 0, 0), "BACK", "EASE_OUT")
visible(noeud, tp6 - 0.05, P(7) + 0.05)
rivs = vide("Rivets", (0, 0, 0), noeud)
for i in range(5):
    for j in range(5):
        sphere(f"Rivet{i}{j}", (-1.2 + 0.6 * i, -0.09, -1.2 + 0.6 * j), 0.13, M["rivet"], 2, parent=rivs)
visible(rivs, triv - 0.1, P(7) + 0.05)
cle_emission(M["rivet"], 0, 0); cle_emission(M["rivet"], triv - 0.1, 0); cle_emission(M["rivet"], triv + 0.1, 30)
cle_emission(M["rivet"], tcool, 25); cle_emission(M["rivet"], tcool + 1.6, 0.0)
cle(rivs, "scale", tcool, (1, 1, 1)); cle(rivs, "scale", tcool + 1.6, (0.85, 1.0, 0.85))

# 10. pluie et rouille, puis peinture
tp7 = P(7); trust = W("rusts"); ts8 = SO(7); tpaint = W("painted")
val("Rouille", 0, 0); val("Rouille", W("rain") + 0.2, 0); val("Rouille", trust + 1.2, 1.0)
val("Peinture", tp7 - 0.05, 1e4, "CONSTANT"); val("Peinture", tp7, -5)
val("Peinture", tpaint - 0.2, -5); val("Peinture", W("repainted") + 2.0, 330)
pluie = vide("Pluie")
for i in range(420):
    x = random.uniform(-150, 150); y = random.uniform(-420, -60); z0 = random.uniform(0, 260)
    g = cylindre(f"Goutte{i}", (x, y, z0), 0.06, 5.0, M["pluie"], 5, parent=pluie)
    per = random.uniform(0.6, 0.9); off = random.uniform(0, per)
    tt = tp7 - off
    while tt < ts8 + 0.8:
        cle(g, "location", tt, (x, y, 270), "LINEAR"); cle(g, "location", tt + per, (x, y, -5), "LINEAR")
        tt += per
visible(pluie, tp7 - 0.05, ts8 + 0.6)
# ciel couvert pendant la pluie
cle(sol_, "energy", tp7 - 0.3, 3.2); cle(sol_, "energy", tp7 + 0.4, 0.6)
cle(sol_, "energy", ts8 + 0.3, 0.6); cle(sol_, "energy", ts8 + 1.2, 3.2)
# fin : lumiere du soir
tfin = Wc("And", 1) if True else 0
cle(sol_, "color", tfin - 0.5, (1.0, 0.96, 0.9)); cle(sol_, "color", tfin + 2.0, (1.0, 0.7, 0.45))
cle(soleil_o, "rotation_euler", tfin - 0.5, (R(42), R(-25), R(-40))); cle(soleil_o, "rotation_euler", tfin + 2.0, (R(74), R(-20), R(-60)))

# ------------------------------------------------------------------ camera
cam, cible = camera(30)
cam.data.clip_end = 8000; cam.data.clip_start = 0.1
D = 560
C3 = (c3[0], c3[1])
PLANS = [
    (0.0,            (0, -D, 28), (0, 0, 150), 30, "c"),          # l'obelisque de pierre
    (P(1),           (18, -120, 5), (0, -30, 16), 26, "c"),       # la base qui s'ecrase
    (SO(1),          (0, -D, 28), (0, 0, 150), 30, "c"),          # colonne de fer
    (P(2) + 1.5,     (12, -170, 4), (0, 0, 22), 28, "g"),         # elle s'enfonce
    (SO(2),          (0, -D, 30), (0, 0, 150), 30, "c"),          # treillis
    (W("lattice") + 0.5, (30, -70, 55), (0, 0, 75), 28, "g"),    # zoom sur le treillis
    (P(3),           (0, -D, 40), (30, 0, 160), 30, "c"),         # le vent
    (SO(3),          (0, -D + 60, 22), (0, 0, 145), 30, "c"),     # la vraie forme
    (W("curve"),     (-40, -420, 12), (0, 0, 140), 32, "g"),
    (P(4),           (0, -230, 30), (0, 0, 35), 28, "c"),          # 4 jambes separees
    (W("meet"),      (150, 150, 20), (40, 40, 45), 28, "g"),       # l'ecart
    (SO(4),          (C3[0] + 33, C3[1] + 22, 4), (C3[0] + 13, C3[1] + 13, 2.5), 32, "c"),   # verins
    (W("perfectly") - 0.4, (150, 150, 20), (40, 40, 45), 28, "c"),
    (P(5),           (25, -118, 2.5), (0, 0, 45), 20, "c"),       # lever les poutres
    (SO(5),          (25, -120, 70), (0, 0, 110), 26, "c"),       # grues qui grimpent
    (P(6),           (JX + 9, JY - 14, JZ + 3), (JX, JY, JZ), 32, "c"),     # le noeud d'assemblage
    (W("rivets") - 0.3, (JX + 5, JY - 8, JZ + 1.5), (JX, JY, JZ), 34, "g"),
    (P(7),           (0, -330, 22), (0, 0, 110), 30, "c"),        # pluie et rouille
    (SO(7),          (0, -430, 22), (0, 0, 140), 30, "c"),        # peinture
    (tfin,           (0, -650, 18), (0, 0, 160), 30, "c"),        # fin
]
TR = 0.8
def cam_set(t, p, v, lens):
    cle(cam, "location", t, p); cle(cible, "location", t, v)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f(t))
prev = None
for (t, p, v, lens, mode) in PLANS:
    p = Vector(p); v = Vector(v)
    if prev is None: cam_set(t, p, v, lens)
    elif mode == "c": cam_set(t - 1 / 24, *prev); cam_set(t, p, v, lens)
    else: cam_set(t, *prev); cam_set(t + TR, p, v, lens)
    prev = (p, v, lens)
# lent travelling final
cam_set(DUREE, prev[0] + Vector((0, 140, 8)), prev[1], prev[2])
for ob in (cam, cible, cam.data):
    for fc in _fcurves(ob):
        for k in fc.keyframe_points:
            k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
        fc.update()
for (t, *_r, mode) in PLANS[1:]:
    if mode != "c": continue
    for ob in (cam, cible, cam.data):
        for fc in _fcurves(ob):
            for k in fc.keyframe_points:
                if abs(k.co.x - f(t - 1 / 24)) < 0.5: k.interpolation = "CONSTANT"
# dernier segment : lineaire doux
for ob in (cam, cible, cam.data):
    for fc in _fcurves(ob):
        ks = list(fc.keyframe_points)
        if len(ks) > 1: ks[-2].interpolation = "SINE"

# ------------------------------------------------------------------ rendu
for o in bpy.data.objects:
    if o.type == "LIGHT": o.visible_camera = False
if REAL:
    realiste.ciel_hdri(1.0)
rendu(s, 16)
s.render.motion_blur_shutter = 0.3
lancer(s, os.path.join(ICI, "apercu"))

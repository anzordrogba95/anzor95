"""Video 'Les pieges du Viet-cong' (94 s) - jungle reelle (Poly Haven), piste, fosse punji en coupe, tunnels de Cu Chi.
python scene_pieges.py --apercu [--out DIR]   : quelques images fixes de controle
python scene_pieges.py [--test 1,5,9] [--range 1:2250] [--out DOSSIER]"""
import sys, math, random, json, os
sys.path.insert(0, "/home/user/outils")
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion, noise
from commun import *
from commun import _fcurves
import commun
from plan import T, TX0, TX1, TZ, COULOIR_Z, PUITS_X, RX
R = math.radians
TAU = 2 * math.pi
REAL = os.environ.get("REALISTE") == "1"
if REAL:
    import realiste
    realiste.HDRI = "rainforest_trail"

DUREE = 93.8
s = init(DUREE, graine=7)
random.seed(7)

# ------------------------------------------------------------------ materiaux
def pbr(nom, tex, taille, rgb=(0.3, 0.25, 0.2), relief=0.5, clair=1.0, teinte=None, ft=0.0):
    m = mat(nom, rgb, 0.8)
    if REAL:
        realiste._pbr(m, tex, taille, teinte=teinte, force_teinte=ft, relief=relief, clair=clair)
    return m
M = dict(
    sol=pbr("SolJungle", "forest_leaves_02", 1.6, (0.2, 0.15, 0.08), 0.6),
    piste=pbr("PisteJungle", "brown_mud_leaves_01", 1.8, (0.25, 0.17, 0.1), 0.7),
    terre=pbr("TerreCoupe", "red_laterite_soil_stones", 1.2, (0.45, 0.2, 0.1), 0.8),
    paroi=pbr("ParoiFosse", "excavated_soil_wall", 1.0, (0.35, 0.22, 0.12), 0.9, clair=0.8),
    bambou=pbr("Bambou", "bamboo_veneer", 0.25, (0.55, 0.45, 0.25), 0.3, teinte=(0.7, 0.6, 0.35), ft=0.4),
    baton=pbr("Baton", "bark_brown_02", 0.12, (0.3, 0.2, 0.12), 0.5),
    eau=mat("Ruisseau", (0.05, 0.08, 0.06), 0.03, alpha=0.35),
    noir=mat("Ombre", (0.01, 0.01, 0.01), 0.9),
)

# ------------------------------------------------------------------ terrain
def grille(nom, x0, x1, y0, y1, pas, m, garder, hauteur, mat_face=None, mats=None, parent=None):
    """grille de faces (pas en m) ; garder(cx,cy) -> bool ; hauteur(x,y) -> z ; mat_face(cx,cy) -> index materiau"""
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    nx, ny = int(round((x1 - x0) / pas)), int(round((y1 - y0) / pas))
    V = {}
    def v(i, j):
        if (i, j) not in V:
            x, y = x0 + i * pas, y0 + j * pas
            V[(i, j)] = bm.verts.new((x, y, hauteur(x, y)))
        return V[(i, j)]
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + (i + 0.5) * pas, y0 + (j + 0.5) * pas
            if not garder(cx, cy):
                continue
            fc = bm.faces.new((v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)))
            if mat_face: fc.material_index = mat_face(cx, cy)
            fc.smooth = True
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, None, parent)
    for mm in (mats or [m]):
        ob.data.materials.append(mm)
    return ob

PISTE_L = 0.75                       # demi-largeur de la piste (le long de x)
def relief(x, y):
    z = 0.35 * noise.noise(Vector((x * 0.08, y * 0.08, 0.3))) + 0.08 * noise.noise(Vector((x * 0.6, y * 0.6, 1.7)))
    k = min(1.0, max(0.0, (abs(y) - PISTE_L) / 2.0))          # piste plus plate, legerement creusee
    zp = -0.04 + 0.015 * noise.noise(Vector((x * 1.5, y * 1.5, 4.0)))
    z = zp * (1 - k) + z * k
    d = max(abs(x), abs(y))                                      # zone de la fosse : parfaitement raccordee
    z = z * min(1.0, max(0.0, (d - 1.5) / 2.5))
    g = math.exp(-((x - RX) / 1.25) ** 4)                         # lit du ruisseau (berges raides)
    return z - 0.6 * g
def mat_sol(cx, cy):
    return 1 if abs(cy + 0.15 * math.sin(cx * 0.3)) < PISTE_L + 0.1 * noise.noise(Vector((cx, cy, 0))) else 0
GR = 40.0
def zone_T(x, y): return TX0 <= x < TX1 and -17 < y < 0       # devant le bloc des tunnels (cache pendant la coupe)
sol = grille("Sol", -GR, GR, -GR, GR, 0.5, M["sol"], lambda x, y: not (abs(x) < 2 and abs(y) < 2) and not zone_T(x, y), relief, mat_sol, [M["sol"], M["piste"]])
sol_T = grille("SolTunnels", -GR, GR, -GR, GR, 0.5, M["sol"], zone_T, relief, mat_sol, [M["sol"], M["piste"]])
for g_ in (sol, sol_T):
    sd = g_.modifiers.new("sd", "SUBSURF"); sd.levels = 1; sd.render_levels = 2
# zone de la fosse : grille fine, decoupee en avant (y<0) / arriere pour la vue en coupe
FX, FY, FZ = 0.45, 0.3, 1.0           # demi-longueur, demi-largeur, profondeur de la fosse
def hors_fosse(x, y): return not (abs(x) < FX and abs(y) < FY)
sol_ar = grille("SolFosseArriere", -2, 2, 0, 2, 0.05, M["piste"], lambda x, y: hors_fosse(x, y), lambda x, y: -0.04 if abs(y) < 1.5 else 0.0)
sol_av = grille("SolFosseAvant", -2, 2, -2, 0, 0.05, M["piste"], lambda x, y: hors_fosse(x, y), lambda x, y: -0.04 if abs(y) < 1.5 else 0.0)
# les grilles fines : piste vers le centre, sol de jungle sur les bords
for g in (sol_ar, sol_av):
    g.data.materials.clear(); g.data.materials.append(M["sol"]); g.data.materials.append(M["piste"])
    for p in g.data.polygons:
        c = p.center; p.material_index = 1 if abs(c.y) < PISTE_L + 0.25 else 0
# raccord du niveau : le grand sol est a -0.04 sur la piste aussi (relief fondu a 0 pres de la zone)
# parois de la fosse
def quad(nom, pts, m, parent=None):
    me = bpy.data.meshes.new(nom); me.from_pydata(pts, [], [list(range(len(pts)))]); me.update()
    return nouveau(nom, me, m, parent)
Z0 = -0.04
fosse = vide("Fosse", (0, 0, 0))
parois = [quad("ParoiFond", [(-FX, FY, Z0), (FX, FY, Z0), (FX, FY, -FZ), (-FX, FY, -FZ)], M["paroi"], fosse),
          quad("ParoiG", [(-FX, -FY, Z0), (-FX, FY, Z0), (-FX, FY, -FZ), (-FX, -FY, -FZ)], M["paroi"], fosse),
          quad("ParoiD", [(FX, FY, Z0), (FX, -FY, Z0), (FX, -FY, -FZ), (FX, FY, -FZ)], M["paroi"], fosse),
          quad("FondFosse", [(-FX, -FY, -FZ), (-FX, FY, -FZ), (FX, FY, -FZ), (FX, -FY, -FZ)], M["paroi"], fosse)]
paroi_av = quad("ParoiAvant", [(FX, -FY, Z0), (-FX, -FY, Z0), (-FX, -FY, -FZ), (FX, -FY, -FZ)], M["paroi"], fosse)
# coupe de terrain (vue "musee") : plan y=0 troue par la fosse, flancs et fond du bloc
PROF = 1.8
coupe = vide("Coupe", (0, 0, 0))
for pts in ([(-2, 0, Z0), (-FX, 0, Z0), (-FX, 0, -FZ), (FX, 0, -FZ), (FX, 0, Z0), (2, 0, Z0), (2, 0, -PROF), (-2, 0, -PROF)],):
    me = bpy.data.meshes.new("FaceCoupe"); bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]; f_ = bm.faces.new(vs); bm.to_mesh(me); bm.free()
    face = nouveau("FaceCoupe", me, M["terre"], coupe)
# epaisseur de la coupe : bord superieur herbeux
boite("LevreCoupe", -2, 2, -0.02, 0.0, Z0 - 0.06, Z0, M["sol"], parent=coupe)
quad("FlancG", [(-2, -2, Z0), (-2, 0, Z0), (-2, 0, -PROF), (-2, -2, -PROF)], M["terre"], coupe)
quad("FlancD", [(2, 0, Z0), (2, -2, Z0), (2, -2, -PROF), (2, 0, -PROF)], M["terre"], coupe)
quad("FondBloc", [(-2, -2, -PROF), (2, -2, -PROF), (2, 0, -PROF), (-2, 0, -PROF)], M["terre"], coupe)

# ------------------------------------------------------------------ pieux de bambou
pieux = []
random.seed(11)
for i in range(7):
    for j in range(4):
        x = -FX + 0.08 + i * (2 * FX - 0.16) / 6 + random.uniform(-0.02, 0.02)
        y = -FY + 0.07 + j * (2 * FY - 0.14) / 3 + random.uniform(-0.02, 0.02)
        L = random.uniform(0.35, 0.55)
        p = cylindre("Pieu", (0, 0, L / 2), 0.016, L, M["bambou"], 12, r_haut=0.001)
        p.data.transform(Matrix.Translation((0, 0, L / 2))); p.location = (x, y, -FZ)
        p.rotation_euler = (random.uniform(-0.12, 0.12), random.uniform(-0.12, 0.12), random.uniform(0, 6))
        pieux.append(p)
# ------------------------------------------------------------------ couvercle : treillis de baguettes + feuilles et terre
couv = vide("Couvercle", (0, 0, Z0))
baguettes = []
for k in range(9):
    x = -FX - 0.05 + k * (2 * FX + 0.1) / 8
    b = cylindre("Baguette", (x, 0, -0.012), 0.006, 2 * FY + 0.16, M["baton"], 8, axe="Y", parent=couv); b.rotation_euler.z += random.uniform(-0.05, 0.05); baguettes.append(b)
for k in range(5):
    y = -FY - 0.03 + k * (2 * FY + 0.06) / 4
    b = cylindre("Baguette", (0, y, -0.002), 0.005, 2 * FX + 0.16, M["baton"], 8, axe="X", parent=couv); b.rotation_euler.z += random.uniform(-0.04, 0.04); baguettes.append(b)
natte = boite("Natte", -FX - 0.06, FX + 0.06, -FY - 0.06, FY + 0.06, 0.004, 0.012, M["piste"], parent=couv)
dc = natte.modifiers.new("ss", "SUBSURF"); dc.levels = 3; dc.render_levels = 3; dc.subdivision_type = "SIMPLE"
tx = bpy.data.textures.new("Bosses", "CLOUDS"); tx.noise_scale = 0.06
dd = natte.modifiers.new("bosses", "DISPLACE"); dd.texture = tx; dd.strength = 0.012
feuilles = []
if REAL:
    for k in range(10):
        f_ = realiste.instance("bark_debris_01", (random.uniform(-0.6, 0.6), random.uniform(-0.45, 0.45), Z0 + 0.01), random.uniform(0, 6), ech=random.uniform(0.5, 0.9))
        f_.parent = couv; f_.location.z -= Z0; feuilles.append(f_)

# ------------------------------------------------------------------ jungle : vrais modeles Poly Haven
ARBRES = ["island_tree_01", "island_tree_02", "island_tree_03", "pachira_aquatica_01"]
PLANTES = ["fern_02", "calathea_orbifolia_01", "anthurium_botany_01", "shrub_01", "shrub_02", "shrub_03", "shrub_04", "nettle_plant", "periwinkle_plant"]
SOL = ["root_cluster_01", "root_cluster_02", "rock_moss_set_01", "moss_01", "dead_tree_trunk", "tree_stump_01"]
jungle = []
if REAL:
    def place(nom, x, y, h):
        try:
            o = realiste.instance(nom, (x, y, relief(x, y) - 0.02), random.uniform(0, TAU), hauteur=h)
            jungle.append(o); return o
        except Exception as e:
            print("modele", nom, e)
    random.seed(3)
    for k in range(45):                                    # grands arbres
        x, y = random.uniform(-GR, GR), random.uniform(-GR, GR)
        if abs(y) < 3.0: continue
        place(random.choice(ARBRES), x, y, random.uniform(9, 18))
    for k in range(320):                                   # sous-bois dense, bords de piste
        x = random.uniform(-18, 18); y = random.choice((-1, 1)) * (PISTE_L + 0.7 + random.expovariate(1 / 3.0))
        if abs(x) < 2.2 and abs(y) < 2.2: continue
        if -15 < x < 5 and -3.8 < y < 0: continue          # cote camera : premier plan degage
        if abs(x - RX) < 1.7: continue
        place(random.choice(PLANTES), x, y, random.uniform(0.5, 2.2))
    for k in range(160):
        x = random.uniform(-18, 18); y = random.choice((-1, 1)) * (PISTE_L + 0.3 + random.expovariate(1 / 2.5))
        if abs(x) < 2.2 and abs(y) < 2.2: continue
        if abs(x - RX) < 1.7: continue
        place(random.choice(SOL), x, y, random.uniform(0.2, 0.8))
    for (x, y) in ((-1.4, 1.1), (1.3, 1.2), (0.2, 1.6), (-3.9, 2.2), (-2.6, 2.3)):   # plantes au bord de la fosse
        place(random.choice(["fern_02", "calathea_orbifolia_01", "shrub_02"]), x, y, random.uniform(0.6, 1.0))

# objets "source" de modeles (geometry nodes) restes dans la scene : exclus du rendu direct
for lc_ in bpy.context.view_layer.layer_collection.children:
    if lc_.name.endswith("_geometry_nodes"): lc_.exclude = True; print("EXCLU", lc_.name)
for o_ in bpy.context.scene.collection.objects:
    if o_.name.endswith("_geometry_nodes"): o_.hide_render = True; print("CACHE_SRC", o_.name)

# ------------------------------------------------------------------ outils d'animation
def fenetres(ob, inter):
    """visible au rendu seulement pendant les intervalles [(t0, t1), ...]"""
    for o in [ob] + list(ob.children_recursive):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        for a, b in inter:
            o.hide_render = False; o.keyframe_insert("hide_render", frame=max(1, f(a)))
            o.hide_render = True; o.keyframe_insert("hide_render", frame=f(b))
        for fc in _fcurves(o):
            if fc.data_path == "hide_render":
                for k in fc.keyframe_points: k.interpolation = "CONSTANT"
def masques(ob, inter):
    """cache au rendu pendant les intervalles"""
    for o in [ob] + list(ob.children_recursive):
        o.hide_render = False; o.keyframe_insert("hide_render", frame=1)
        for a, b in inter:
            o.hide_render = True; o.keyframe_insert("hide_render", frame=max(1, f(a)))
            o.hide_render = False; o.keyframe_insert("hide_render", frame=f(b))
        for fc in _fcurves(o):
            if fc.data_path == "hide_render":
                for k in fc.keyframe_points: k.interpolation = "CONSTANT"
def lineaire(ob):
    for fc in _fcurves(ob):
        if fc.data_path != "hide_render":
            for k in fc.keyframe_points: k.interpolation = "LINEAR"

# ------------------------------------------------------------------ ruisseau, herbes hautes, berge
def m_eau():
    m = bpy.data.materials.new("EauRuisseau"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.32, 0.28, 0.16, 1); b.inputs["Roughness"].default_value = 0.04
    b.inputs["Transmission Weight"].default_value = 0.92; b.inputs["IOR"].default_value = 1.333
    tc = N.new("ShaderNodeTexCoord"); n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 3.0; n1.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], n1.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.02
    L.new(n1.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    vol = N.new("ShaderNodeVolumeAbsorption"); vol.inputs["Color"].default_value = (0.55, 0.5, 0.3, 1); vol.inputs["Density"].default_value = 1.6
    L.new(vol.outputs[0], N["Material Output"].inputs["Volume"])
    return m
eau = boite("Ruisseau", RX - 1.3, RX + 1.3, -14, 14, -0.9, -0.32, m_eau())
def pieu(x, y, z, L, rx=0.0, ry=0.0, nom="Pieu"):
    p = cylindre(nom, (0, 0, L / 2), 0.015, L, M["bambou"], 10, r_haut=0.001)
    p.data.transform(Matrix.Translation((0, 0, L / 2))); p.location = (x, y, z); p.rotation_euler = (rx, ry, random.uniform(0, 6))
    return p
random.seed(21)
for k in range(12):                                     # sous l'eau, pointes vers l'amont de la piste
    x = RX + random.uniform(-0.45, 0.45); y = random.uniform(-0.7, 0.7)
    pieu(x, y, relief(x, y) + 0.02, random.uniform(0.22, 0.3), random.uniform(-0.15, 0.15), R(random.uniform(15, 30)))
for k in range(9):                                      # au pied de la berge, la ou l'on saute
    x = RX + 0.95 + random.uniform(-0.08, 0.08); y = random.uniform(-0.65, 0.65)
    pieu(x, y, relief(x, y) + 0.01, random.uniform(0.32, 0.42), random.uniform(-0.12, 0.12), R(random.uniform(10, 25)))
if REAL:
    for k in range(40):                                 # herbes hautes au bord de la piste
        x = RX + random.uniform(1.6, 4.6); y = random.uniform(0.7, 2.2)
        o = realiste.instance(random.choice(["fern_02", "shrub_01", "shrub_03", "nettle_plant"]), (x, y, relief(x, y) - 0.02), random.uniform(0, TAU), hauteur=random.uniform(0.6, 1.0))
        jungle.append(o)
for k in range(8):                                      # pieux caches dans l'herbe
    x = RX + random.uniform(2.0, 4.2); y = random.uniform(0.7, 1.0)
    pieu(x, y, relief(x, y), random.uniform(0.3, 0.4), random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2))

# ------------------------------------------------------------------ bloc des tunnels de Cu Chi (coupe en y = 0)
coupeT = vide("CoupeTunnels", (0, 0, 0))
M["argile"] = pbr("ArgileTunnel", "red_laterite_soil_stones", 0.9, (0.35, 0.22, 0.12), 1.0, clair=0.6)
bloc = boite("BlocTunnels", TX0, TX1, 0.0, 1.9, TZ, -0.05, M["argile"], parent=coupeT)
decoupe = bpy.data.collections.new("Decoupes"); bpy.context.scene.collection.children.link(decoupe)
SALLES = [("Puits", 3.0, 3.6, COULOIR_Z, 0.4, 0.8), ("CouloirHaut", 3.0, 15.8, COULOIR_Z, -1.65, 0.9),
          ("Cuisine", 4.4, 7.6, -4.3, -2.7, 1.35), ("Dortoir", 10.6, 13.8, -4.3, -2.75, 1.35), ("Abri", 8.5, 10.3, COULOIR_Z, -1.2, 1.0),
          ("Puits2", 9.0, 9.6, -5.6, -2.0, 0.8), ("CouloirBas", 6.0, 16.2, -5.6, -4.85, 0.9), ("Hopital", 13.2, 16.6, -7.0, -4.85, 1.4),
          ("Puits3", 7.0, 7.5, -4.3, -2.0, 0.75), ("Puits4", 12.0, 12.5, -2.8, -2.0, 0.7)]
for nom, x0, x1, z0, z1, y1 in SALLES:
    c = boite("D_" + nom, x0, x1, -0.3, y1, z0, z1, M["paroi"])
    bv = c.modifiers.new("arc", "BEVEL"); bv.width = min(0.25, (z1 - z0) * 0.3); bv.segments = 4
    for cc in list(c.users_collection): cc.objects.unlink(c)
    decoupe.objects.link(c); c.hide_render = True; c.display_type = "WIRE"
bo = bloc.modifiers.new("tunnels", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.operand_type = "COLLECTION"; bo.collection = decoupe; bo.solver = "EXACT"
decoupe.hide_render = True
# mobilier
def poser_ph(nom, loc, h, rz=0.0, parent=coupeT):
    if not REAL: return None
    o = realiste.instance(nom, loc, rz, hauteur=h); o.parent = parent; return o
poser_ph("brass_pot_01", (6.0, 0.65, -4.15), 0.26)
for k in range(3):
    a = TAU * k / 3; sphere("Pierre", (6.0 + 0.16 * math.cos(a), 0.65 + 0.16 * math.sin(a), -4.25), 0.07, M["paroi"], 2, parent=coupeT)
for k in range(5):
    b_ = cylindre("Bois", (6.0, 0.65, -4.27), 0.018, 0.4, M["baton"], 8, axe="X", parent=coupeT); b_.rotation_euler.z += TAU * k / 5
feu = bpy.data.lights.new("Feu", "POINT"); feu.energy = 35; feu.color = (1.0, 0.45, 0.12); feu.shadow_soft_size = 0.1
feuo = bpy.data.objects.new("Feu", feu); col().objects.link(feuo); feuo.location = (6.0, 0.65, -4.18); feuo.parent = coupeT
flamme = sphere("Flamme", (6.0, 0.65, -4.22), 0.05, mat_emission("FlammeM", (1.0, 0.4, 0.08), 12.0), 2, parent=coupeT); flamme.scale = (1, 1, 1.6)
toile_h = mat("Hamac", (0.12, 0.13, 0.07), 0.9, bruit=0.3, echelle=200.0)
for k, yy in enumerate((0.45, 0.95)):                   # hamacs du dortoir
    courbe("Hamac", [(10.75 + 2.9 * j / 8, yy, -3.05 - 0.1 * k - 0.45 * math.sin(math.pi * j / 8)) for j in range(9)], 0.05, toile_h, parent=coupeT)
boite("Natte_dortoir", 10.9, 13.4, 0.4, 1.2, -4.3, -4.28, M["baton"], parent=coupeT)
poser_ph("Lantern_01", (13.3, 1.05, -4.3), 0.3)
lamp1 = bpy.data.lights.new("LampeDortoir", "POINT"); lamp1.energy = 14; lamp1.color = (1.0, 0.65, 0.3)
lo1 = bpy.data.objects.new("LampeDortoir", lamp1); col().objects.link(lo1); lo1.location = (13.3, 1.0, -4.05); lo1.parent = coupeT
# hopital : lit de bambou, couverture, caisse, lanterne
for (x, y) in ((14.0, 0.35), (15.8, 0.35), (14.0, 0.95), (15.8, 0.95)):
    cylindre("PiedLit", (x, y, -6.75), 0.025, 0.5, M["bambou"], 10, parent=coupeT)
boite("Lit", 13.95, 15.85, 0.3, 1.0, -6.52, -6.46, M["baton"], parent=coupeT)
boite("Couverture", 14.3, 15.8, 0.32, 0.98, -6.46, -6.4, toile_h, parent=coupeT)
boite("Caisse", 16.0, 16.5, 0.5, 1.0, -7.0, -6.6, M["baton"], parent=coupeT)
for k in range(3): cylindre("Fiole", (16.1 + 0.12 * k, 0.65, -6.53), 0.025, 0.14, mat("Verre", (0.6, 0.7, 0.6), 0.05), 12, parent=coupeT)
poser_ph("Lantern_01", (16.35, 0.85, -6.6), 0.28)
lamp2 = bpy.data.lights.new("LampeHopital", "POINT"); lamp2.energy = 20; lamp2.color = (1.0, 0.65, 0.3)
lo2 = bpy.data.objects.new("LampeHopital", lamp2); col().objects.link(lo2); lo2.location = (16.3, 0.85, -6.3); lo2.parent = coupeT
# musee : ampoules le long du couloir
ampoules = vide("Ampoules", (0, 0, 0))
for k in range(12):
    x = 3.4 + k * 1.1
    sphere("Ampoule", (x, 0.45, -1.78), 0.03, mat_emission("AmpouleM", (1.0, 0.75, 0.4), 30.0), 2, parent=ampoules)
    la = bpy.data.lights.new("AmpL", "POINT"); la.energy = 4; la.color = (1.0, 0.7, 0.4); la.shadow_soft_size = 0.03
    lo = bpy.data.objects.new("AmpL", la); col().objects.link(lo); lo.location = (x, 0.45, -1.85); lo.parent = ampoules
# eclairage de la coupe des tunnels (lumiere du "diorama")
lt = bpy.data.lights.new("LumiereTunnels", "AREA"); lt.shape = "RECTANGLE"; lt.size = 14; lt.size_y = 6; lt.color = (1.0, 0.92, 0.8)
lto = bpy.data.objects.new("LumiereTunnels", lt); col().objects.link(lto); lto.location = (9.8, -7.0, -2.8); lto.rotation_euler = (R(90), 0, 0)

# ------------------------------------------------------------------ soldats MakeHuman (prepares par soldats.py, animes par anim_soldats.py)
import numpy as np
import fusil
SOLDATS_BLEND = os.environ.get("SOLDATS_BLEND", "/home/user/assets/soldats.blend")
with bpy.data.libraries.load(SOLDATS_BLEND, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith(("GI_", "VC_"))]
for o in dst.objects:
    if o: col().objects.link(o)
A = np.load(os.path.join(ICI, "anim_soldats.npz"))
NFR = len(A["FRAMES"])
def courbes(idb, chemin, vals, groupe=None):
    """vals : tableau (NFR, n) -> une fcurve par composante, une cle par image"""
    act = idb.animation_data.action if idb.animation_data and idb.animation_data.action else None
    if act is None:
        idb.animation_data_create(); act = bpy.data.actions.new(idb.name + "_A"); idb.animation_data.action = act
    fr = np.arange(1, NFR + 1, dtype=np.float32)
    for j in range(vals.shape[1]):
        idb.keyframe_insert(chemin, index=j, frame=1)
        fc = next(c for c in _fcurves(idb) if c.data_path == chemin and c.array_index == j)
        fc.keyframe_points.clear(); fc.keyframe_points.add(NFR)
        co = np.empty(NFR * 2, np.float32); co[0::2] = fr; co[1::2] = vals[:, j]
        fc.keyframe_points.foreach_set("co", co)
        fc.keyframe_points.foreach_set("interpolation", np.full(NFR, 1, np.int32))   # LINEAR
        fc.update()
def vis_cles(objs, VIS):
    chg = [0] + [i for i in range(1, NFR) if VIS[i] != VIS[i - 1]]
    for o in objs:
        for i in chg:
            o.hide_render = not bool(VIS[i]); o.keyframe_insert("hide_render", frame=i + 1)
        for fc in _fcurves(o):
            if fc.data_path == "hide_render":
                for k in fc.keyframe_points: k.interpolation = "CONSTANT"
def matrices(ob, MF):
    L_, Rr, S_ = [], [], []
    prec = None
    for i in range(NFR):
        m = Matrix(MF[i].reshape(4, 4).tolist())
        l, q, sc = m.decompose(); e = q.to_euler("XYZ", prec) if prec else q.to_euler("XYZ"); prec = e
        L_.append(tuple(l)); Rr.append(tuple(e)); S_.append(tuple(sc))
    courbes(ob, "location", np.array(L_)); courbes(ob, "rotation_euler", np.array(Rr)); courbes(ob, "scale", np.array(S_))
SOLD = {}
for n in ("GI_1", "GI_2", "GI_3", "VC_1", "VC_2"):
    rig = bpy.data.objects[n + "_rig"]
    objs = [rig] + [o for o in bpy.data.objects if o.parent == rig or (o.parent and o.parent.parent == rig)]
    Q = A[n + "_Q"]; noms = list(A[n + "_OS"])
    var = Q.std(axis=0).max(axis=1) > 1e-5
    for j, bn in enumerate(noms):
        pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
        if var[j]: courbes(rig, 'pose.bones["%s"].rotation_quaternion' % bn, Q[:, j, :])
        else: pb.rotation_quaternion = tuple(Q[0, j])
    courbes(rig, 'pose.bones["root"].location', A[n + "_LOCR"])
    courbes(rig, "location", A[n + "_RIG"][:, :3]); courbes(rig, "rotation_euler", A[n + "_RIG"][:, 3:])
    VIS = A[n + "_VIS"]
    vis_cles(objs, VIS)
    if n.startswith("GI"):
        fz = fusil.m16("M16_" + n); matrices(fz, A[n + "_MF"]); vis_cles([fz], VIS * A[n + "_AR"])
    EX = A[n + "_EX"]
    if (EX == 1).any():                     # sonde metallique
        me = bpy.data.meshes.new("Sonde"); bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.006, radius2=0.004, depth=1.0, matrix=Matrix.Translation((0.5, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
        bm.to_mesh(me); bm.free(); so_ = nouveau("Sonde", me, mat("Acier", (0.55, 0.55, 0.55), 0.3, metal=1.0))
        matrices(so_, A[n + "_MX"]); vis_cles([so_], (EX == 1).astype(np.int8))
    if (EX == 2).any():                     # lampe torche
        sl = bpy.data.lights.new("Torche", "SPOT"); sl.energy = 60; sl.spot_size = R(40); sl.spot_blend = 0.4; sl.color = (1.0, 0.95, 0.8); sl.shadow_soft_size = 0.02
        so_ = bpy.data.objects.new("Torche", sl); col().objects.link(so_)
        corps = cylindre("TorcheCorps", (0, 0, 0.06), 0.018, 0.16, mat("Olive", (0.1, 0.12, 0.06), 0.6), 12, parent=so_)
        verre = sphere("TorcheVerre", (0, 0, -0.03), 0.02, mat_emission("TorcheV", (1.0, 0.95, 0.8), 20.0), 2, parent=so_)
        matrices(so_, A[n + "_MX"]); vis_cles([so_, corps, verre], (EX == 2).astype(np.int8))
    SOLD[n] = rig

# ------------------------------------------------------------------ lumiere
ciel_vif(1.6, nuages=False)
sun = bpy.data.lights.new("Soleil", "SUN"); sun.energy = 5.0; sun.angle = R(2.5); sun.color = (1.0, 0.93, 0.8)
so = bpy.data.objects.new("Soleil", sun); col().objects.link(so); so.rotation_euler = (R(35), R(10), R(60))
cam, cvise = camera(30)
lc = bpy.data.lights.new("LumiereCoupe", "AREA"); lc.energy = 0.0; lc.size = 2.5; lc.color = (1.0, 0.9, 0.75)
lumcoupe = bpy.data.objects.new("LumiereCoupe", lc); col().objects.link(lumcoupe); lumcoupe.location = (0.5, -1.6, 0.15); lumcoupe.rotation_euler = (R(65), 0, R(15))
cam.data.clip_start = 0.01

# ------------------------------------------------------------------ chronologie du decor
DUREE_T = DUREE
CP = [(23.0, 30.3), (61.0, DUREE_T + 1)]          # coupe de la fosse visible
CT = [(61.0, DUREE_T + 1)]                         # coupe des tunnels visible
fenetres(coupe, CP); masques(sol_av, CP); masques(paroi_av, CP)
fenetres(coupeT, CT); masques(sol_T, CT); fenetres(lto, CT); fenetres(feuo, CT); fenetres(lo1, CT); fenetres(lo2, CT)
fenetres(ampoules, [(T["musee"] - 0.3, DUREE_T + 1)])
for a, b in CP:
    cle(lc, "energy", max(0, a - 0.01), 0.0, "CONSTANT"); cle(lc, "energy", a, 90.0, "CONSTANT"); cle(lc, "energy", b, 0.0, "CONSTANT")
cle(lt, "energy", 0, 0.0, "CONSTANT"); cle(lt, "energy", 61.0, 900.0); cle(lt, "energy", T["musee"] - 0.5, 900.0); cle(lt, "energy", T["musee"] + 0.8, 250.0)
# pieux : poussent un par un au moment du mot
for k, p in enumerate(pieux):
    t0 = T["pieux"] - 0.2 + 0.03 * k
    cle(p, "scale", 0, (1, 1, 1), "CONSTANT"); cle(p, "scale", T["jungle"], (1, 1, 0.001), "CONSTANT")
    cle(p, "scale", t0, (1, 1, 0.001), "BEZIER"); cle(p, "scale", t0 + 0.45, (1, 1, 1))
# couvercle : en place au debut ; retire pendant l'explication ; repose piece par piece ; s'effondre sous le pied
morceaux = baguettes + [natte] + feuilles
random.seed(5)
for k, o in enumerate(morceaux):
    L0 = o.location.copy(); r0 = o.rotation_euler.copy()
    if k < len(baguettes): t_pose = T["cadre"] + 0.12 * k
    elif o is natte: t_pose = T["feuilles"] - 0.1
    else: t_pose = T["feuilles"] + 0.4 + 0.2 * (k - len(baguettes) - 1)
    fenetres(o, [(0, T["jungle"]), (t_pose, DUREE_T + 1)])
    cle(o, "location", 0, L0, "CONSTANT"); cle(o, "location", T["jungle"], L0 + Vector((0, 0, 0.35)), "CONSTANT")
    cle(o, "location", t_pose, L0 + Vector((0, 0, 0.35))); cle(o, "location", t_pose + 0.35, L0)
    cle(o, "rotation_euler", t_pose + 0.35, r0)
    tc = T["pas"] + 0.05 + random.uniform(0, 0.12)     # effondrement
    cle(o, "location", tc, L0); cle(o, "rotation_euler", tc, r0)
    fin = L0 + Vector((random.uniform(-0.1, 0.1), random.uniform(-0.08, 0.08), -0.62 + random.uniform(-0.05, 0.05)))
    cle(o, "location", tc + 0.42, fin, "CONSTANT")
    cle(o, "rotation_euler", tc + 0.42, (r0.x + random.uniform(-0.6, 0.6), r0.y + random.uniform(-0.6, 0.6), r0.z), "CONSTANT")
STATIQUE = {}

# ------------------------------------------------------------------ camera : visees cles -> trajectoire continue lissee
K = [  # (t, position, cible, focale)
    (0.0, (1.7, -1.0, 0.28), (-3.5, 0.0, 0.9), 30),
    (4.4, (0.9, -0.75, 0.22), (-1.8, 0.0, 0.6), 30),
    (5.9, (0.55, -0.6, 0.45), (0.0, 0.0, -0.02), 30),
    (8.0, (-0.8, -2.6, 6.0), (0.0, 0.0, 3.5), 26),
    (11.2, (-15, -12, 14), (0, 0, 4), 22),
    (13.6, (-11, -11, 15), (2, 2, 5), 22),
    (15.4, (-5.2, -3.6, 2.0), (-3.3, 1.75, 0.6), 30),
    (19.0, (-4.2, -1.1, 1.0), (-3.3, 1.75, 0.6), 40),
    (20.0, (-2.2, -1.9, 1.0), (0.0, 0.3, -0.2), 30),
    (22.4, (1.0, -1.7, 1.0), (0.0, 0.3, -0.3), 28),
    (23.6, (0.45, -1.8, -0.2), (0.0, 0.0, -0.55), 22),
    (27.4, (0.3, -1.45, -0.42), (0.0, 0.0, -0.75), 20),
    (29.6, (-0.35, -1.3, -0.5), (0.0, 0.05, -0.72), 22),
    (30.9, (1.0, -1.6, 0.75), (0.0, 0.1, -0.15), 28),
    (33.4, (1.05, -1.25, 0.85), (0.0, 0.1, -0.05), 30),
    (36.4, (0.65, -1.05, 0.6), (0.0, 0.0, -0.02), 30),
    (39.8, (2.3, -1.1, 0.5), (-0.6, 0.05, 0.0), 28),
    (41.6, (2.4, -0.95, 0.45), (-1.6, 0.0, 0.55), 28),
    (43.4, (1.3, -1.45, 0.65), (-0.45, 0.0, 0.5), 30),
    (44.6, (1.1, -1.9, 0.9), (-0.5, 0.0, 0.3), 28),
    (46.2, (-0.1, -2.7, 1.1), (-0.8, 0.0, 0.45), 26),
    (47.2, (-0.6, -2.1, 1.0), (-0.5, 0.2, 6.0), 24),
    (48.8, (-0.6, -2.1, 1.0), (-0.5, 0.6, 8.0), 24),
    (49.8, (-3.2, -2.6, 1.5), (-0.9, 0.0, 0.4), 26),
    (51.8, (-3.6, 1.8, 1.7), (-0.9, 0.0, 0.4), 26),
    (53.0, (RX + 2.0, -1.9, 0.45), (RX, 0.0, -0.45), 26),
    (53.9, (RX + 2.3, -1.6, 0.45), (RX + 2.6, 0.9, 0.2), 28),
    (55.1, (RX + 1.8, -1.2, 0.25), (RX + 0.9, 0.1, -0.35), 26),
    (57.2, (RX + 3.0, -1.3, 0.4), (RX + 2.3, 0.0, 0.15), 30),
    (58.6, (RX + 2.0, -0.9, 0.18), (RX + 1.85, 0.05, 0.05), 36),
    (60.4, (RX + 3.2, -2.0, 1.0), (RX + 1.4, 0.0, 0.2), 26),
    (61.0, (-2.0, -9.0, 5.0), (4.0, 0.0, -1.0), 24),
    (61.6, (6.5, -9.0, 1.6), (8.0, 0.0, -2.0), 24),
    (63.6, (9.5, -12.5, -0.6), (9.5, 0.0, -3.2), 24),
    (65.2, (6.0, -2.6, -3.3), (6.0, 0.6, -3.7), 30),
    (66.4, (12.2, -2.5, -3.3), (12.2, 0.6, -3.6), 30),
    (67.6, (14.9, -2.8, -5.7), (14.9, 0.6, -6.0), 30),
    (69.6, (10.0, -3.7, -0.55), (9.0, 0.4, -0.75), 24),
    (72.2, (10.4, -3.5, -0.45), (9.4, 0.4, -0.65), 24),
    (73.4, (3.0, -2.4, 1.1), (4.4, 0.2, 0.3), 28),
    (75.6, (3.4, -1.3, 0.6), (4.2, 0.25, 0.05), 30),
    (77.4, (5.2, -2.3, -1.8), (5.2, 0.4, -2.1), 26),
    (79.8, (7.2, -1.1, -1.95), (5.6, 0.45, -2.1), 30),
    (82.2, (5.5, -17.0, 3.5), (6.0, 0.0, -2.0), 24),
    (85.6, (2.0, -15.0, 6.0), (4.0, 0.0, -0.5), 24),
    (87.4, (3.75, -0.75, 1.62), (4.6, 0.15, 1.58), 45),
    (88.4, (3.65, -0.6, 1.6), (4.6, 0.15, 1.6), 45),
    (89.4, (2.6, -1.6, -1.85), (6.0, 0.45, -2.0), 26),
    (91.6, (5.2, -0.7, -1.95), (9.0, 0.45, -2.05), 26),
    (DUREE_T, (8.2, -0.45, -1.95), (12.0, 0.45, -2.05), 26),
]
def lis01(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def cam_at(t):
    for (t0, p0, v0, l0), (t1, p1, v1, l1) in zip(K, K[1:]):
        if t0 <= t <= t1:
            u = lis01((t - t0) / (t1 - t0))
            return Vector(p0).lerp(Vector(p1), u), Vector(v0).lerp(Vector(v1), u), l0 + (l1 - l0) * u
    return Vector(K[-1][1]), Vector(K[-1][2]), K[-1][3]
rendu(s, samples=16)
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6
NF = f(DUREE_T)
cib, sph, foc = [], [], []
for fr in range(1, NF + 1):
    p, v, lens = cam_at((fr - 1) / FPS)
    d = p - v; r = d.length
    cib.append(tuple(v)); foc.append(lens)
    sph.append((math.log(r), math.atan2(d.y, d.x), math.asin(max(-1, min(1, d.z / r)))))
cib = np.array(cib); sph = np.array(sph); foc = np.array(foc, float)
sph[:, 1] = np.unwrap(sph[:, 1])
def lisser(x, sigma_s):
    sg = sigma_s * FPS; k = np.arange(-int(4 * sg), int(4 * sg) + 1); w = np.exp(-0.5 * (k / sg) ** 2); w /= w.sum()
    pad = len(k) // 2
    xp = np.concatenate([np.repeat(x[:1], pad, 0), x, np.repeat(x[-1:], pad, 0)], 0)
    return np.stack([np.convolve(xp[:, j], w, mode="valid") for j in range(x.shape[1])], 1)
cib = lisser(cib, 0.35); sph = lisser(sph, 0.45); foc = lisser(foc[:, None], 0.6)[:, 0]
CAMP = []
for i in range(NF):
    fr = i + 1; t = i / FPS
    lr, az, el = sph[i]
    az += 0.035 * math.sin(TAU * t / 11.0); el += 0.02 * math.sin(TAU * t / 8.0 + 1.0)
    r = math.exp(lr) * (1.0 + 0.04 * math.sin(TAU * t / 6.5))
    v = Vector(cib[i]); p = v + r * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    CAMP.append((p, v))
    cam.location = p; cam.keyframe_insert("location", frame=fr)
    cvise.location = v; cvise.keyframe_insert("location", frame=fr)
    cam.data.lens = float(foc[i]); cam.data.keyframe_insert("lens", frame=fr)
    cam.data.dof.focus_distance = r; cam.data.dof.keyframe_insert("focus_distance", frame=fr)
# vegetation qui boucherait la vue : cachee par blocs de 12 images (pas les arbres)
def rayon(o):
    c = o.instance_collection
    if c is None: return 0.0
    if "r_" not in c:
        xs = [abs(v_[i]) for ob in c.all_objects if ob.type == "MESH" for v_ in ((ob.matrix_world @ Vector(b)) for b in ob.bound_box) for i in (0, 1)]
        c["r_"] = max(xs) if xs else 0.0
    return c["r_"] * o.scale.x
BLOC = 12
for o in jungle:
    arbre_ = o.name.startswith(tuple(ARBRES))
    q = o.location; ra = rayon(o); rr = 0.35 + 0.7 * ra; bouche = []
    stat = []
    if abs(q.x) < 2.7 + ra and -4.5 < q.y < 0.45 + ra: stat += CP
    if TX0 - 0.8 - ra < q.x < TX1 + 0.8 + ra and -16 < q.y < 0.45 + ra: stat += CT
    for b0 in range(0, NF, BLOC):
        hit = False
        if arbre_: bouche.append(False); continue
        for i in range(b0, min(NF, b0 + BLOC), 4):
            p, v = CAMP[i]; d = v - p; L_ = d.length; d = d / L_
            w = q - p; tq = w.dot(d)
            if (w.xy.length < ra + 0.5) and q.z < p.z + 1.5: hit = True; break     # touche la camera
            if tq < -0.3 or tq > 0.62 * L_ + 0.3: continue
            lat = (w - d * tq).length
            hf = math.atan(18.0 / foc[i]) + 0.1
            if lat < math.tan(hf) * max(tq, 0.0) + 0.6 * ra + 0.2: hit = True; break
        bouche.append(hit)
    ext = [bouche[j] or (j > 0 and bouche[j - 1]) or (j + 1 < len(bouche) and bouche[j + 1]) for j in range(len(bouche))]
    inter = []; deb = None
    for j, h in enumerate(ext + [False]):
        if h and deb is None: deb = j
        if not h and deb is not None: inter.append((deb * BLOC / FPS, j * BLOC / FPS)); deb = None
    inter = sorted(inter + stat); fus_ = []
    for a, b in inter:
        if fus_ and a <= fus_[-1][1] + 0.05: fus_[-1] = (fus_[-1][0], max(fus_[-1][1], b))
        else: fus_.append((a, b))
    if fus_: masques(o, fus_)
s.render.use_motion_blur = True; s.render.motion_blur_shutter = 0.4
if os.environ.get("NOEAU"): eau.hide_render = True
if os.environ.get("CACHE_TOUT"):
    garde = os.environ["CACHE_TOUT"].split(",")
    for o in bpy.data.objects:
        if o.type in ("MESH", "EMPTY", "CURVE") and o.name not in garde and o.users_scene:
            o.animation_data_clear() if o.type != "EMPTY" or o.instance_type == "COLLECTION" else None; o.hide_render = True
if os.environ.get("NOJUNGLE"):
    for o in jungle:
        if o.name.startswith(tuple(os.environ["NOJUNGLE"].split(","))): o.animation_data_clear(); o.hide_render = True
if os.environ.get("NOARBRE"):
    for o in jungle:
        if o.name.startswith(tuple(ARBRES)): o.animation_data_clear(); o.hide_render = True
if os.environ.get("DBG"):
    o_ = bpy.data.objects.get("island_tree_01_geometry_nodes")
    print("GN", o_.dimensions, o_.location, [c.name for c in o_.users_collection], [m.type for m in o_.modifiers], o_.parent)
    print("USERS", [ (e.name, tuple(round(c,1) for c in e.location), round(e.scale.x,2)) for e in jungle if e.instance_collection and o_.name in e.instance_collection.all_objects][:50])
    for t_ in (53.2,):
        s.frame_set(f(t_)); p = CAMP[f(t_) - 1][0]
        dg = bpy.context.evaluated_depsgraph_get()
        for inst in dg.object_instances:
            ob = inst.object
            if ob.type not in ("MESH", "VOLUME", "CURVE"): continue
            M_ = inst.matrix_world
            pts = [M_ @ Vector(b) for b in ob.bound_box]
            if all(min(q[k] for q in pts) <= p[k] <= max(q[k] for q in pts) for k in range(3)):
                print("DANS", ob.name, inst.parent.name if inst.parent else None, inst.parent.hide_render if inst.parent else None, inst.parent.location if inst.parent else None, (inst.parent.animation_data is not None) if inst.parent else None)
        print("WORLD", s.world.name, s.camera.name, cam.data.lens, cam.data.clip_start, cam.data.clip_end, cam.data.dof.focus_distance)
    for t_ in (53.2, 58.6):
        fr = f(t_); s.frame_set(fr); p, v = CAMP[fr - 1]
        print("RELIEF", round(relief(p.x, p.y), 2), [o.name for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and all(a <= c <= b for a, b, c in zip([min((o.matrix_world @ Vector(bb))[k] for bb in o.bound_box) for k in range(3)], [max((o.matrix_world @ Vector(bb))[k] for bb in o.bound_box) for k in range(3)], p))])
        print("CAM", t_, tuple(round(c, 2) for c in p), tuple(round(c, 2) for c in v), tuple(round(c,2) for c in cam.matrix_world.translation))
        for o in jungle:
            if (o.location - p).length < 2.5: print("  ", o.name, tuple(round(c, 2) for c in o.location), "cache" if o.hide_render else "VISIBLE", round(rayon(o), 2))
    sys.exit()
lancer(s, os.path.join(ICI, "images"))

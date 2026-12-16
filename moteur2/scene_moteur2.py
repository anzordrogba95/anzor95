"""Video 'How a modern car engine is built' (90 s) : moteur diesel 4 cylindres moderne a l'echelle reelle.
fonderie alu, chemises, vilebrequin, pistons/bielles, culasse 16 soupapes, distribution, common rail,
combustion (vue rayons X), refroidissement/huile, turbo + intercooler, accessoires + cache, montage dans la voiture.
python scene_moteur2.py [--test 1,5,9] [--range 1:2122] [--out DOSSIER]"""
import sys, math, random, json, os
sys.path.insert(0, "/home/user/outils")
import bpy, bmesh
from mathutils import Vector, Matrix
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

DUREE = 88.4
s = init(DUREE, graine=23)
REAL = os.environ.get("REALISTE") == "1"
if REAL:
    import realiste
    realiste.REMPLACE["SableMoule"] = lambda m: realiste._pbr(m, "aerial_beach_01", 0.6, relief=0.6)

# ------------------------------------------------------------------ temps cles
t_but = T("But"); t_pb = T("First"); t_pour = T("pour"); t_sand = T("sand"); t_piece = T("One", 2)
t_block = T("block"); t_soft = T("soft"); t_rub = T("rub"); t_press = T("press"); t_sleeves = T("sleeves")
t_next = T("Next"); t_spin = T("spin"); t_lay = T("lay"); t_crank = T("crankshaft"); t_oiled = T("oiled")
t_bolt = T("bolt"); t_then = T("Then"); t_rings = T("rings"); t_rod = T("rod"); t_slide = T("Slide")
t_top = T("Now"); t_bolt2 = T("bolt", 2); t_head = T("head"); t_sixteen = T("sixteen"); t_camsh = T("camshafts")
t_every = T("every"); t_moment = T("moment"); t_timing = T("timing"); t_ties = T("ties")
t_fuel = T("fuel"); t_rail = T("rail"); t_two = T("two", 2); t_inject = T("injectors"); t_mist = T("mist")
t_air = T("air"); t_squeezed = T("squeezed"); t_ignite = T("ignite"); t_boom = T("Boom")
t_heat = T("heat"); t_water = T("water"); t_coolant = T("coolant"); t_oilp = T("oil", 2); t_slip = T("slippery")
t_want = T("Want"); t_turbo = T("turbocharger"); t_spins = T("spins"); t_rpm = T("rpm"); t_forces = T("forces")
t_ic = T("intercooler"); t_belt = T("belt"); t_alt = T("alternator"); t_ac = T("conditioning"); t_cover = T("cover")
t_lower = T("lower"); t_connect = T("connect"); t_key = T("key"); t_bravo = T("Congratulations")
t_car = t_lower - 0.15

# ------------------------------------------------------------------ materiaux
def P(m):
    return m.node_tree.nodes["Principled BSDF"]
def peinture_auto(m, coat=1.0):
    P(m).inputs["Coat Weight"].default_value = coat; P(m).inputs["Coat Roughness"].default_value = 0.03
    return m
def mat_x(nom, rgb, rough, metal):
    """materiau qui peut devenir transparent (vue rayons X)."""
    m = mat(nom, rgb, rough, metal=metal, bruit=0.18, echelle=60.0)
    P(m).inputs["Emission Color"].default_value = (1.0, 0.2, 0.02, 1)
    return m
M = dict(
    sol=mat("SolEpoxy", (0.42, 0.45, 0.47), 0.28, bruit=0.06, echelle=3.0), mur=mat("MurBlanc", (0.82, 0.83, 0.84), 0.7),
    panneau=mat("PanneauGris", (0.42, 0.45, 0.48), 0.5, metal=0.3), vert=mat("LigneVerte", (0.05, 0.5, 0.2), 0.5),
    jaune=mat("JauneSecu", (0.95, 0.7, 0.05), 0.45), bleu_p=mat("BleuPoteau", (0.05, 0.18, 0.4), 0.4, metal=0.4),
    led=mat_emission("Led", (1.0, 0.98, 0.94), 14.0), robot=mat("OrangeRobot", (0.95, 0.35, 0.02), 0.35, metal=0.1),
    gris_m=mat("GrisMachine", (0.3, 0.32, 0.34), 0.45, metal=0.5), bac=mat("BacBleu", (0.05, 0.25, 0.75), 0.5),
    stand=mat("StandRouge", (0.6, 0.04, 0.03), 0.4, metal=0.2),
    alu=mat("AluFonderie", (0.5, 0.51, 0.52), 0.5, metal=0.9, bruit=0.18, echelle=60.0), alu_u=mat("AluUsine", (0.8, 0.81, 0.82), 0.22, metal=1.0),
    fonte=mat("Fonte", (0.22, 0.22, 0.23), 0.55, metal=0.9, bruit=0.1), acier=mat("AcierPoli", (0.75, 0.76, 0.78), 0.12, metal=1.0),
    acier_f=mat("AcierBruni", (0.28, 0.29, 0.31), 0.35, metal=1.0), vis=mat("Visserie", (0.55, 0.55, 0.55), 0.3, metal=1.0),
    coussinet=mat("Coussinet", (0.8, 0.62, 0.3), 0.18, metal=1.0), noir=mat("PlastiqueNoir", (0.025, 0.025, 0.027), 0.42),
    noir_m=mat("PlastiqueMat", (0.035, 0.035, 0.037), 0.75, bruit=0.05), caoutchouc=mat("Caoutchouc", (0.02, 0.02, 0.02), 0.8),
    joint=mat("JointCulasse", (0.45, 0.46, 0.48), 0.3, metal=1.0), cuivre=mat("CuivreBobine", (0.75, 0.42, 0.22), 0.25, metal=1.0),
    jaune_p=mat("JauneBouchon", (0.95, 0.72, 0.05), 0.35), bleu_f=mat("FiltreBleu", (0.04, 0.12, 0.45), 0.3, metal=0.3),
    turbo_f=mat("TurboFonte", (0.25, 0.22, 0.2), 0.55, metal=0.9, bruit=0.15), bouclier=mat("Bouclier", (0.7, 0.7, 0.72), 0.3, metal=1.0),
    sable=mat("SableMoule", (0.42, 0.33, 0.22), 0.95, bruit=0.2), creuset=mat("Creuset", (0.15, 0.15, 0.16), 0.7, metal=0.5),
    metal_l=mat_emission("AluLiquide", (1.0, 0.55, 0.15), 40.0),
    spray=mat_emission("Spray", (0.85, 0.92, 1.0), 3.0), flamme=mat_emission("Flamme", (1.0, 0.45, 0.08), 30.0),
    air=mat_emission("AirBleu", (0.3, 0.7, 1.0), 6.0), huile=mat_emission("HuileFlux", (1.0, 0.6, 0.05), 8.0),
    fantome=mat_emission("Fantome", (0.1, 0.75, 1.0), 4.0), texte=mat_emission("TexteInfo", (1.0, 1.0, 1.0), 5.0),
    texte_c=mat("TexteCache", (0.75, 0.76, 0.78), 0.2, metal=1.0), lumiere=mat_emission("LumAtelier", (1.0, 0.97, 0.9), 8.0),
)
# blocs (story) : transparents pendant la vue rayons X
m_bloc = mat_x("BlocAlu", (0.5, 0.51, 0.52), 0.5, 0.9)
m_tete = mat_x("CulasseAlu", (0.53, 0.54, 0.55), 0.45, 0.9)
m_chem = mat_x("ChemiseFonte", (0.3, 0.3, 0.31), 0.35, 1.0)
m_eau = mat("EauRefroid", (0.05, 0.4, 0.95), 0.1)
P(m_eau).inputs["Alpha"].default_value = 0.5
P(m_eau).inputs["Emission Color"].default_value = (0.1, 0.5, 1.0, 1); P(m_eau).inputs["Emission Strength"].default_value = 2.0
m_airc = mat_emission("AirChaud", (0.5, 0.75, 1.0), 0.0)
MC = dict(
    caisse=peinture_auto(mat("CarrosserieBleu", (0.02, 0.07, 0.2), 0.25, metal=0.6)),
    vitre=mat("VitreTeintee", (0.01, 0.012, 0.015), 0.03, metal=0.2), noir=mat("NoirBrillant", (0.01, 0.01, 0.012), 0.15),
    pneu=mat("Pneu", (0.025, 0.025, 0.025), 0.75), jante=mat("JanteAlu", (0.55, 0.56, 0.58), 0.2, metal=1.0),
    disque=mat("DisqueFrein", (0.4, 0.4, 0.42), 0.35, metal=1.0), etrier=mat("EtrierRouge", (0.7, 0.03, 0.02), 0.3),
    led=mat_emission("LedPhare", (0.92, 0.96, 1.0), 25.0), feu=mat_emission("FeuLed", (1.0, 0.02, 0.01), 12.0),
    baie=mat("BaieMoteur", (0.05, 0.05, 0.055), 0.55, metal=0.3), chrome=mat("Chrome", (0.9, 0.9, 0.92), 0.05, metal=1.0),
    bocal=mat("BocalBlanc", (0.85, 0.85, 0.8), 0.4), rose=mat_emission("LiquideRose", (1.0, 0.25, 0.6), 0.6),
)
P(MC["vitre"]).inputs["Alpha"].default_value = 0.78

if REAL:
    realiste.HDRI = "autoshop_01"
ciel_vif(0.5, nuages=False)
cam, cvise = camera(35)

# ------------------------------------------------------------------ outils geometrie
def bev(ob, w=0.002, seg=2, angle=40):
    b = ob.modifiers.new("bev", "BEVEL"); b.width = w; b.segments = seg; b.limit_method = "ANGLE"
    b.angle_limit = R(angle); b.harden_normals = False
    lisse(ob)
    return ob
def figer(ob):
    """applique les modificateurs (booleens, biseaux) une fois pour toutes."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear(); ob.data = me
    return ob
def percer(ob, coupes, biseau=None):
    for c in coupes:
        b = ob.modifiers.new("trou", "BOOLEAN"); b.object = c; b.operation = "DIFFERENCE"; b.solver = "EXACT"
    if biseau:
        bev(ob, biseau)
    figer(ob)
    for c in coupes:
        bpy.data.objects.remove(c, do_unlink=True)
    return ob
def hull2(pts):
    pts = sorted(set((round(a, 6), round(b, 6)) for a, b in pts))
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]
def cercle(cy, cz, r, n=24, a0=0, a1=TAU):
    return [(cy + r * math.cos(a0 + (a1 - a0) * k / n), cz + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
def profil_x(nom, poly, x0, x1, m, parent=None, loc=(0, 0, 0)):
    """polygone (y,z) extrude selon x."""
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    av = [bm.verts.new((x0, y, z)) for y, z in poly]; ar = [bm.verts.new((x1, y, z)) for y, z in poly]
    bm.faces.new(av); bm.faces.new(list(reversed(ar)))
    for i in range(len(poly)):
        j = (i + 1) % len(poly); bm.faces.new([av[i], av[j], ar[j], ar[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent); ob.location = loc
    return ob
def tube(nom, r_in, r_out, h, m, loc=(0, 0, 0), segs=40, axe="Z", parent=None, a0=0.0, a1=TAU):
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    ferme = abs(a1 - a0 - TAU) < 1e-6
    n = segs if ferme else segs + 1
    ring = []
    for k in range(n):
        a = a0 + (a1 - a0) * k / segs; c, sn = math.cos(a), math.sin(a)
        ring.append([bm.verts.new((r * c, r * sn, z)) for (r, z) in ((r_in, -h / 2), (r_out, -h / 2), (r_out, h / 2), (r_in, h / 2))])
    for k in range(segs):
        A, B = ring[k], ring[(k + 1) % n]
        for j in range(4):
            bm.faces.new([A[j], B[j], B[(j + 1) % 4], A[(j + 1) % 4]])
    if not ferme:
        bm.faces.new(list(reversed(ring[0]))); bm.faces.new(ring[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent); ob.location = loc
    if axe == "X": ob.rotation_euler = (0, math.pi / 2, 0)
    elif axe == "Y": ob.rotation_euler = (math.pi / 2, 0, 0)
    return lisse(ob)
def tuyau(nom, pts, r, m, parent=None, ordre=3):
    cu = bpy.data.curves.new(nom, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 4; cu.resolution_u = 16; cu.use_fill_caps = True
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    sp.order_u = min(ordre, len(pts)); sp.use_endpoint_u = True
    return nouveau(nom, cu, m, parent)
def ressort(nom, loc, r, h, tours, fil, m, parent=None):
    pts = []
    n = int(tours * 16)
    for k in range(n + 1):
        a = TAU * tours * k / n
        pts.append((r * math.cos(a), r * math.sin(a), h * k / n))
    cu = bpy.data.curves.new(nom, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = fil; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    ob = nouveau(nom, cu, m, parent); ob.location = loc
    return ob
def boulon(nom, loc, r, h, m, parent=None, axe="Z"):
    """vis a tete hexagonale + rondelle ; origine sous la tete."""
    e = vide(nom, loc, parent)
    cylindre("Tete", (0, 0, h * 0.5), r, h, m, 6, parent=e)
    cylindre("Rondelle", (0, 0, 0.0007), r * 1.25, 0.0014, m, 20, parent=e)
    cylindre("Tige", (0, 0, -0.02), r * 0.55, 0.04, m, 10, parent=e)
    if axe == "X": e.rotation_euler = (0, math.pi / 2, 0)
    elif axe == "-X": e.rotation_euler = (0, -math.pi / 2, 0)
    elif axe == "Y": e.rotation_euler = (-math.pi / 2, 0, 0)
    elif axe == "-Y": e.rotation_euler = (math.pi / 2, 0, 0)
    elif axe == "-Z": e.rotation_euler = (math.pi, 0, 0)
    return e
def pignon(nom, r, ep, n, m, loc, parent=None, dent=0.006, axe="X"):
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=max(24, n * 2), radius1=r, radius2=r, depth=ep)
    for k in range(n):
        a = TAU * k / n
        mt = Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((r + dent * 0.4, 0, 0)) @ Matrix.Diagonal((dent * 1.4, TAU * r / n * 0.45, ep, 1))
        bmesh.ops.create_cube(bm, size=1.0, matrix=mt)
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent); ob.location = loc
    if axe == "X": ob.rotation_euler = (0, math.pi / 2, 0)
    return ob
def poulie(nom, r, ep, m, loc, parent=None, gorges=5):
    e = vide(nom, loc, parent)
    for k in range(gorges):
        cylindre("Gorge", ((k - (gorges - 1) / 2) * ep / gorges, 0, 0), r - (0.0015 if k % 2 else 0), ep / gorges, m, 40, axe="X", parent=e)
    cylindre("Moyeu", (ep * 0.55, 0, 0), r * 0.35, 0.006, M["vis"], 6, axe="X", parent=e)
    for k in range(5):
        a = TAU * k / 5
        cylindre("Allege", (ep * 0.52, r * 0.62 * math.cos(a), r * 0.62 * math.sin(a)), r * 0.16, 0.002, M["noir"], 16, axe="X", parent=e)
    return e
def boucle_chemin(centres, n=240):
    """chemin ferme (convexe) autour de poulies/pignons [(y,z,r)] dans le plan YZ."""
    pts = []
    for (cy, cz, r) in centres:
        pts += cercle(cy, cz, r, 64)[:-1]
    h = hull2(pts)
    # reechantillonnage regulier
    L = [0.0]
    for i in range(len(h)):
        a, b = h[i], h[(i + 1) % len(h)]
        L.append(L[-1] + math.dist(a, b))
    tot = L[-1]; out = []
    j = 0
    for k in range(n):
        d = tot * k / n
        while L[j + 1] < d: j += 1
        a, b = h[j], h[(j + 1) % len(h)]; u = (d - L[j]) / max(1e-9, L[j + 1] - L[j])
        out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out, tot
def lien_chemin(nom, chemin, x, m, parent, maillon=True, larg=0.009, ep=0.004):
    """chaine/courroie : maillons poses le long du chemin. Retourne l'objet (rotation par decalage)."""
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    n = len(chemin)
    for k in range(n):
        a, b = chemin[k], chemin[(k + 1) % n]
        cy, cz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        ang = math.atan2(b[1] - a[1], b[0] - a[0]); lng = math.dist(a, b)
        if maillon:
            mt = Matrix.Translation((x, cy, cz)) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Diagonal((larg, lng * 0.92, ep, 1))
            bmesh.ops.create_cube(bm, size=1.0, matrix=mt)
            mt = Matrix.Translation((x, a[0], a[1])) @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Diagonal((ep * 0.6, ep * 0.6, larg * 1.15, 1))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.5, radius2=0.5, depth=1.0, matrix=mt)
        else:
            mt = Matrix.Translation((x, cy, cz)) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Diagonal((larg, lng * 1.02, ep, 1))
            bmesh.ops.create_cube(bm, size=1.0, matrix=mt)
    bm.to_mesh(me); bm.free()
    return nouveau(nom, me, m, parent)
def texte3d(nom, body, taille, m, loc, rot=(R(90), 0, 0), parent=None, ext=0.002):
    cu = bpy.data.curves.new(nom, "FONT"); cu.body = body; cu.size = taille; cu.extrude = ext; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    ob = bpy.data.objects.new(nom, cu); col().objects.link(ob); cu.materials.append(m)
    ob.location = loc; ob.rotation_euler = rot
    if parent: ob.parent = parent
    return ob

# ------------------------------------------------------------------ animation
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
def arrive(ob, t, d=0.6, depuis=(0, 0, 0.3), t_off=None, easing="EASE_OUT", interp="CUBIC"):
    """la piece arrive en glissant depuis base+depuis jusqu'a sa place."""
    base = Vector(ob.location)
    cle(ob, "location", t, base + Vector(depuis)); cle(ob, "location", t + d, base, interp, easing)
    for fc in _fcurves(ob):
        if fc.data_path == "location":
            for k in fc.keyframe_points:
                if int(round(k.co.x)) == f(t): k.interpolation = interp; k.easing = easing
    montrer(ob, t, t_off)
def visser(bo, t, d=0.35, tours=4):
    base = Vector(bo.location); ax = bo.matrix_basis.to_3x3() @ Vector((0, 0, 1))
    r0 = tuple(bo.rotation_euler)
    cle(bo, "location", t, base + ax * 0.03); cle(bo, "location", t + d, base, "LINEAR")
    bo.rotation_mode = "XYZ"
    e = vide("PivotVis", (0, 0, 0), bo)
    for ch in list(bo.children):
        if ch is not e: ch.parent = e
    cle(e, "rotation_euler", t, (0, 0, 0)); cle(e, "rotation_euler", t + d, (0, 0, TAU * tours), "LINEAR")
    montrer(bo, t)
def lisse01(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
def cle_input(inp, t, v):
    inp.default_value = v; inp.keyframe_insert("default_value", frame=f(t))
def constant(ob, path):
    for fc in _fcurves(ob):
        if fc.data_path == path:
            for k in fc.keyframe_points: k.interpolation = "CONSTANT"

# ------------------------------------------------------------------ decor : usine moderne d'assemblage
boite("SolEpoxy", -14, 14, -12, 12, -0.1, 0.0, M["sol"])
boite("MurFond", -14, 14, 9.0, 9.3, 0, 8, M["mur"]); boite("MurG", -14.3, -14, -12, 9.3, 0, 8, M["mur"])
boite("MurD", 14, 14.3, -12, 9.3, 0, 8, M["mur"]); boite("MurAvant", -14, 14, -12.3, -12, 0, 8, M["mur"])
boite("Plinthe", -14, 14, 8.9, 9.0, 0, 1.2, M["panneau"])
for x in range(-12, 13, 4):
    boite("Poteau", x - 0.15, x + 0.15, 8.6, 8.9, 0, 8, M["bleu_p"])
    boite("Poteau", x - 0.15, x + 0.15, -11.9, -11.6, 0, 8, M["bleu_p"])
for y in (-8, -4, 0, 4, 8):                                # rampes LED au plafond
    for x in (-9, -3, 3, 9):
        boite("RampeLed", x - 2.2, x + 2.2, y - 0.08, y + 0.08, 6.0, 6.06, M["led"])
        courbe("Suspente", [(x - 2, y, 6.06), (x - 2, y, 8)], 0.006, M["gris_m"])
for (x0, x1, y0, y1) in ((-1.6, 1.6, -1.6, -1.5), (-1.6, 1.6, 1.5, 1.6), (-1.6, -1.5, -1.6, 1.6), (1.5, 1.6, -1.6, 1.6)):
    boite("LigneSol", x0, x1, y0, y1, 0.0, 0.003, M["jaune"])
for (x0, x1, y0, y1) in ((-14, 14, -3.0, -2.9), (-14, 14, 5.4, 5.5)):
    boite("Allee", x0, x1, y0, y1, 0.0, 0.003, M["vert"])
# ligne d'assemblage au fond : convoyeur + robots
boite("Convoyeur", -12, 12, 6.6, 7.6, 0.7, 0.85, M["gris_m"])
for x in range(-11, 12, 2):
    boite("PiedConv", x - 0.05, x + 0.05, 6.7, 7.5, 0, 0.7, M["gris_m"])
def robot(x, y, rz):
    b = vide("Robot", (x, y, 0)); b.rotation_euler = (0, 0, rz)
    cylindre("RobotSocle", (0, 0, 0.25), 0.35, 0.5, M["gris_m"], 32, parent=b)
    cylindre("RobotTour", (0, 0, 0.7), 0.28, 0.4, M["robot"], 32, parent=b)
    bras = vide("Bras", (0, 0, 0.95), b); bras.rotation_euler = (0, R(-35), 0)
    o = boite("BrasA", -0.12, 0.12, -0.14, 0.14, 0, 1.2, M["robot"], parent=bras); bev(o, 0.04, 3)
    av = vide("AvantBras", (0, 0, 1.2), bras); av.rotation_euler = (0, R(100), 0)
    o = boite("BrasB", -0.09, 0.09, -0.1, 0.1, 0, 1.0, M["robot"], parent=av); bev(o, 0.03, 3)
    cylindre("Poignet", (0, 0, 1.05), 0.07, 0.12, M["gris_m"], 20, parent=av)
    return b
robot(-6, 5.9, R(20)); robot(-1.5, 5.9, R(-15)); robot(4.5, 5.9, R(30)); robot(9, 5.9, R(-25))
for k, x in enumerate((-10.5, -7.5, 7.5, 10.5)):        # moteurs finis sur la ligne
    boite("MoteurLigne", x - 0.25, x + 0.25, 6.9, 7.3, 0.85, 1.3, M["alu"] if k % 2 else M["noir"])
# rayonnages de bacs bleus
for x in (-12.6, 12.6):
    for z in (0.05, 0.75, 1.45, 2.15):
        boite("EtagereRack", x - 0.5, x + 0.5, -6, 3, z, z + 0.04, M["gris_m"])
        for y in [-5.6 + 0.62 * k for k in range(14)]:
            boite("Bac", x - 0.35, x + 0.35, y, y + 0.5, z + 0.04, z + 0.34, M["bac"])
    for y in (-6, -1.5, 3):
        boite("MontantRack", x - 0.52, x + 0.52, y - 0.03, y + 0.03, 0, 2.6, M["jaune"])
# eclairage
for (x, y, e, sz) in ((0.8, -1.2, 120, 1.6), (-1.4, 1.5, 150, 2.0), (2.5, 3.0, 250, 2.5), (-3.0, -2.0, 120, 2.0)):
    la = bpy.data.lights.new("Plafond", "AREA"); la.energy = e; la.size = sz; la.color = (1.0, 0.97, 0.92)
    lo = bpy.data.objects.new("Plafond", la); col().objects.link(lo); lo.location = (x, y, 3.4)
la = bpy.data.lights.new("Rim", "AREA"); la.energy = 60; la.size = 1.0; la.color = (0.85, 0.92, 1.0)
lo = bpy.data.objects.new("Rim", la); col().objects.link(lo); lo.location = (-1.2, 1.4, 1.6); lo.rotation_euler = (R(-60), R(-30), 0)
if REAL:
    for (nom, loc, rz, h) in (("metal_tool_chest", (-1.9, 1.9, 0), R(200), 1.0), ("tool_cart", (-1.9, -1.3, 0), R(80), 0.9),
                              ("steel_frame_shelves_01", (-4.5, 3.2, 0), R(180), 2.0), ("korean_fire_extinguisher_01", (-2.7, 3.4, 0), 0, 0.6),
                              ("Barrel_01", (4.6, -2.0, 0), 0, 0.9), ("Barrel_01", (5.2, -1.6, 0), 1.0, 0.9)):
        try:
            realiste.instance(nom, loc, rz, hauteur=h)
        except Exception as e:
            print("modele", nom, e)

# ------------------------------------------------------------------ banc moteur (stand rotatif)
Z0 = 1.05                         # axe du vilebrequin
st = vide("Stand", (0, 0, 0))
for o in (boite("StandPied", -0.75, -0.65, -0.05, 0.05, 0, Z0 - 0.06, M["stand"], parent=st),
          boite("StandBase", -0.95, -0.45, -0.05, 0.05, 0, 0.08, M["stand"], parent=st),
          boite("StandBase2", -0.75, -0.65, -0.5, 0.5, 0, 0.08, M["stand"], parent=st)):
    bev(o, 0.006)
for (x, y) in ((-0.9, 0), (-0.7, -0.45), (-0.7, 0.45), (-0.5, 0)):
    cylindre("Roulette", (x, y, 0.04), 0.04, 0.03, M["caoutchouc"], 20, axe="Y", parent=st)
cylindre("StandTete", (-0.66, 0, Z0), 0.06, 0.12, M["stand"], 32, axe="X", parent=st)
cylindre("StandManivelle", (-0.66, 0.0, Z0 + 0.15), 0.008, 0.2, M["acier"], 12, parent=st)
bras_st = vide("BrasStand", (0, 0, Z0))          # tourne avec le moteur
cylindre("PlateauStand", (-0.6, 0, 0), 0.05, 0.03, M["stand"], 32, axe="X", parent=bras_st)
for a in (45, 135, 225, 315):
    barres("BrasCroix", [((-0.6, 0, 0), (-0.27, 0.12 * math.cos(R(a)), 0.12 * math.sin(R(a))))], 0.012, M["stand"], parent=bras_st)
    cylindre("Fixation", (-0.25, 0.12 * math.cos(R(a)), 0.12 * math.sin(R(a))), 0.012, 0.04, M["vis"], 6, axe="X", parent=bras_st)

# ------------------------------------------------------------------ dimensions du moteur (m)
PAS = 0.088
XS = [-1.5 * PAS, -0.5 * PAS, 0.5 * PAS, 1.5 * PAS]
RB = 0.0405                     # alesage 81 mm
RV, LB = 0.0455, 0.145          # course 91 mm, bielle 145 mm
HC = 0.032                      # hauteur de compression
DZ = RV + LB + HC + 0.002       # plan de joint
XF = 0.215                      # face avant (distribution)
PHI = [0.0, math.pi, math.pi, 0.0]
FEU = [0.0, 3 * math.pi, math.pi, 2 * math.pi]     # ordre 1-3-4-2
YI, YE = 0.036, -0.036            # cote admission (+y) / echappement (-y)
def z_piston(a):
    return RV * math.cos(a) + math.sqrt(LB ** 2 - (RV * math.sin(a)) ** 2)

def construire(nom, final=False):
    E = {"root": vide(nom, (0, 0, 0))}
    rt = E["root"]
    mb = M["alu"] if final else m_bloc
    mt = M["alu"] if final else m_tete
    mc = M["fonte"] if final else m_chem
    # ---------------- bloc fondu (une piece)
    haut = boite("BlocHaut", -0.205, 0.205, -0.088, 0.088, 0.045, DZ, mb, parent=rt)
    coupes = [cylindre("COUPE", (x, 0, 0.13), 0.0455, 0.3, mb, 48) for x in XS]
    percer(haut, coupes, 0.003)
    jupe = boite("BlocJupe", -0.205, 0.205, -0.112, 0.112, -0.065, 0.05, mb, parent=rt)
    coupes = [boite("COUPE", -0.19, 0.19, -0.1, 0.1, -0.1, 0.055)]
    percer(jupe, coupes, 0.003)
    E["bloc"] = [haut, jupe]
    for x in (-0.176, -0.088, 0.0, 0.088, 0.176):            # paliers (cloisons du carter)
        o = boite("Palier", x - 0.011, x + 0.011, -0.1, 0.1, 0.0, 0.05, mb, parent=rt)
        percer(o, [cylindre("COUPE", (x, 0, 0), 0.0295, 0.05, mb, 32, axe="X")], 0.0015)
        E["bloc"].append(o)
    # nervures, bossages, face avant
    for sgn in (-1, 1):
        for x in (-0.176, -0.088, 0.0, 0.088, 0.176):
            o = boite("Nervure", x - 0.006, x + 0.006, sgn * 0.088 - 0.004 * (sgn < 0) + 0.0, sgn * 0.088 + 0.008 * (sgn > 0) - 0.0,
                      -0.06, DZ - 0.015, mb, parent=rt)
            if sgn < 0:
                o.location.y = -0.004
            E["bloc"].append(o)
        for x in XS:
            o = cylindre("Bossage", (x, sgn * 0.084, 0.12), 0.024, 0.13, mb, 24, parent=rt); E["bloc"].append(o)
    o = boite("FaceAvant", 0.205, 0.214, -0.1, 0.1, -0.065, DZ - 0.005, mb, parent=rt); bev(o, 0.002); E["bloc"].append(o)
    o = boite("BrideArriere", -0.218, -0.205, -0.125, 0.125, -0.07, DZ - 0.01, mb, parent=rt); bev(o, 0.003); E["bloc"].append(o)
    for (y, z) in ((0.1, 0.1), (-0.1, 0.1), (0.1, -0.05), (-0.1, -0.05)):
        cylindre("TrouBride", (-0.219, y, z), 0.006, 0.003, M["noir"], 16, axe="X", parent=rt)
    o = cylindre("SupportFiltre", (0.02, 0.118, 0.0), 0.034, 0.03, mb, 32, axe="Y", parent=rt); E["bloc"].append(o)
    E["deck"] = []
    for x in [-0.205 + 0.044 * k + 0.0 for k in range(0)]: pass
    for k, x in enumerate((-0.176, -0.088, 0.0, 0.088, 0.176)):     # trous de goujons + passages d'eau du plan de joint
        for y in (-0.062, 0.062):
            E["deck"].append(cylindre("TrouGoujon", (x, y, DZ + 0.0002), 0.0055, 0.001, M["noir"], 16, parent=rt))
    for x in XS:
        for y in (-0.075, 0.075):
            E["deck"].append(cylindre("PassageEau", (x + 0.02, y, DZ + 0.0002), 0.004, 0.001, M["noir"], 12, parent=rt))
    # ---------------- chemises fonte
    E["chemises"] = [tube("Chemise", RB, 0.0455, DZ - 0.05, mc, (x, 0, (DZ + 0.05) / 2), 48, parent=rt) for x in XS]
    # ---------------- vilebrequin
    vil = vide("Vilebrequin", (0, 0, 0), rt); E["vil"] = vil
    xs_pal = [-0.176, -0.088, 0.0, 0.088, 0.176]
    for x in xs_pal:
        cylindre("Tourillon", (x, 0, 0), 0.027, 0.036, M["acier"], 32, axe="X", parent=vil)
    for i, x in enumerate(XS):
        ph = PHI[i]; cy, cz = RV * math.sin(ph), RV * math.cos(ph)
        cylindre("Maneton", (x, cy, cz), 0.024, 0.024, M["acier"], 32, axe="X", parent=vil)
        poly = hull2(cercle(cy, cz, 0.03, 20) + cercle(0, 0, 0.034, 20) +
                     [(0.075 * math.sin(ph + math.pi + d), 0.075 * math.cos(ph + math.pi + d)) for d in [R(a) for a in range(-55, 56, 10)]])
        for dx in (-0.019, 0.019):
            w = profil_x("Bras", poly, x + dx - 0.0075, x + dx + 0.0075, M["acier_f"], parent=vil); bev(w, 0.002)
    cylindre("NezVil", (0.215, 0, 0), 0.02, 0.07, M["acier"], 24, axe="X", parent=vil)
    cylindre("BrideVil", (-0.205, 0, 0), 0.045, 0.012, M["acier"], 40, axe="X", parent=vil)
    pignon("PignonVil", 0.017, 0.008, 19, M["acier_f"], (0.205 + 0.013, 0, 0), vil, dent=0.005)
    # ---------------- coussinets + chapeaux de paliers
    E["coussinets"], E["chapeaux"], E["vis_chap"] = [], [], []
    for x in xs_pal:
        E["coussinets"].append(tube("Coussinet", 0.027, 0.0295, 0.02, M["coussinet"], (x, 0, 0), 32, axe="X", parent=rt, a0=0, a1=math.pi))
        ch = vide("Chapeau", (x, 0, 0), rt)
        o = boite("ChapeauCorps", -0.011, 0.011, -0.055, 0.055, -0.05, 0.0, M["fonte"], parent=ch)
        c2 = cylindre("COUPE", (0, 0, 0), 0.0295, 0.05, M["fonte"], 32, axe="X", parent=ch)
        percer(o, [c2], 0.002)
        tube("CoussinetBas", 0.027, 0.0295, 0.02, M["coussinet"], (0, 0, 0), 32, axe="X", parent=ch, a0=math.pi, a1=TAU)
        E["chapeaux"].append(ch)
        for y in (-0.04, 0.04):
            E["vis_chap"].append(boulon("VisPalier", (x, y, -0.05), 0.0075, 0.007, M["vis"], parent=rt, axe="-Z"))
    # ---------------- pistons + bielles
    E["pistons"], E["bielles"], E["segments"] = [], [], []
    for i, x in enumerate(XS):
        p = vide("Piston", (x, 0, z_piston(PHI[i])), rt)
        cylindre("PistonJupe", (0, 0, -0.005), RB - 0.0004, 0.046, M["alu_u"], 48, parent=p)
        cylindre("PistonTete", (0, 0, HC - 0.009), RB - 0.0006, 0.018, M["alu_u"], 48, parent=p)
        cylindre("BolCombustion", (0, 0, HC + 0.0001), 0.019, 0.0012, M["acier_f"], 32, parent=p)
        cylindre("Axe", (0, 0, 0), 0.0115, 0.072, M["acier"], 20, axe="X", parent=p)
        segs = []
        for k, dz in enumerate((HC - 0.004, HC - 0.0085, HC - 0.0135)):
            sg = tube("Segment", RB - 0.0035, RB + 0.0001, 0.0018 if k < 2 else 0.003, M["acier_f"], (0, 0, dz), 48, parent=p)
            segs.append(sg)
        E["segments"].append(segs)
        E["pistons"].append(p)
        b = vide("Bielle", (x, RV * math.sin(PHI[i]), RV * math.cos(PHI[i])), rt)
        poly = hull2(cercle(0, LB, 0.015, 20) + cercle(0, 0, 0.033, 24))
        w = profil_x("BielleCorps", poly, -0.011, 0.011, M["acier_f"], parent=b); bev(w, 0.002)
        for dx in (-0.0115, 0.0115):
            profil_x("Nervure", hull2(cercle(0, LB - 0.02, 0.006, 8) + cercle(0, 0.04, 0.01, 8)), dx - 0.0005, dx + 0.0005, M["acier"], parent=b)
        for y in (-0.022, 0.022):
            boulon("VisBielle", (0, y, -0.03), 0.005, 0.005, M["vis"], parent=b, axe="-Z")
        E["bielles"].append(b)
    # ---------------- joint + culasse
    E["joint"] = boite("JointCulasse", -0.205, 0.205, -0.088, 0.088, DZ, DZ + 0.0015, M["joint"], parent=rt)
    percer(E["joint"], [cylindre("COUPE", (x, 0, DZ), RB + 0.002, 0.02, M["joint"], 40) for x in XS])
    ZT = DZ + 0.0015
    tete = boite("Culasse", -0.205, 0.205, -0.092, 0.092, ZT, ZT + 0.085, mt, parent=rt)
    percer(tete, [boite("COUPE", -0.195, 0.195, -0.082, 0.082, ZT + 0.03, ZT + 0.2)] +
           [cylindre("COUPE", (x, 0, ZT), RB, 0.012, mt, 40) for x in XS], 0.0025)
    E["culasse"] = [tete]
    for x in (-0.176, -0.088, 0.0, 0.088, 0.176):            # cloisons de paliers d'arbres a cames
        o = boite("Cloison", x - 0.006, x + 0.006, -0.082, 0.082, ZT + 0.03, ZT + 0.065, mt, parent=rt); E["culasse"].append(o)
    E["vis_culasse"] = []
    for x in (-0.176, -0.088, 0.0, 0.088, 0.176):
        for y in (-0.062, 0.062):
            E["vis_culasse"].append(boulon("VisCulasse", (x, y, ZT + 0.03), 0.008, 0.008, M["vis"], parent=rt))
    # soupapes (16) avec ressorts
    E["soupapes"], E["ressorts"] = [], []
    ZS = ZT + 0.03
    for i, x in enumerate(XS):
        for (y, typ) in ((YI, "A"), (YE, "E")):
            for dx in (-0.015, 0.015):
                v = vide("Soupape" + typ, (x + dx, y, 0), rt)
                cylindre("Tige", (0, 0, ZT + 0.03), 0.0028, 0.07, M["acier"], 10, parent=v)
                cylindre("TeteSoupape", (0, 0, ZT + 0.0015), 0.0135 if typ == "A" else 0.012, 0.002, M["acier"], 24, parent=v)
                cylindre("Coupelle", (0, 0, ZS + 0.025), 0.009, 0.003, M["acier"], 20, parent=v)
                cylindre("Poussoir", (0, 0, ZS + 0.031), 0.011, 0.008, M["acier"], 24, parent=v)
                rs = ressort("Ressort", (x + dx, y, ZS), 0.0085, 0.024, 6, 0.0012, M["acier_f"], parent=rt)
                E["soupapes"].append((i, typ, v)); E["ressorts"].append(rs)
    # arbres a cames
    E["cames"] = []
    ZC = ZS + 0.05
    for (y, typ) in ((YI, "A"), (YE, "E")):
        ac = vide("ArbreCames" + typ, (0, y, ZC), rt)
        cylindre("Arbre", (0.005, 0, 0), 0.0115, 0.43, M["acier"], 20, axe="X", parent=ac)
        lobes = []
        for i, x in enumerate(XS):
            for dx in (-0.015, 0.015):
                lb = vide("Came", (x + dx, 0, 0), ac)
                profil_x("Lobe", hull2(cercle(0, 0, 0.015, 24) + cercle(0, -0.009, 0.0105, 16)), -0.006, 0.006, M["acier"], parent=lb)
                lobes.append((i, lb))
        pg = pignon("PignonCame", 0.034, 0.008, 38, M["acier_f"], (XF + 0.003 - 0.0, 0, 0), ac, dent=0.005)
        for k in range(5):
            a = TAU * k / 5
            cylindre("AllegePignon", (XF + 0.0075, 0.019 * math.cos(a), 0.019 * math.sin(a)), 0.006, 0.001, M["noir"], 16, axe="X", parent=ac)
        E["cames"].append((typ, ac, lobes))
    E["chap_cames"] = []
    for (y, _) in ((YI, 0), (YE, 0)):
        for x in (-0.176, -0.088, 0.0, 0.088, 0.176):
            c = vide("ChapeauCame", (x, y, ZC), rt)
            o = boite("ChapCame", -0.007, 0.007, -0.02, 0.02, 0, 0.016, mt, parent=c); bev(o, 0.002)
            for yy in (-0.014, 0.014):
                boulon("VisCame", (0, yy, 0.016), 0.004, 0.004, M["vis"], parent=c)
            E["chap_cames"].append(c)
    # ---------------- distribution : chaine + guides + tendeur
    centres = [(0.0, 0.0, 0.02), (YI, ZC, 0.037), (YE, ZC, 0.037)]
    chemin, Lch = boucle_chemin(centres, 160)
    E["chaine"] = lien_chemin("Chaine", chemin, XF + 0.003, M["acier_f"], rt, maillon=True, larg=0.009, ep=0.005)
    E["chaine_L"] = Lch
    o = tuyau("GuideChaine", [(XF - 0.002, -0.07, 0.05), (XF - 0.002, -0.068, 0.15), (XF - 0.002, -0.06, 0.26)], 0.006, M["noir"], parent=rt)
    o2 = tuyau("Tendeur", [(XF - 0.002, 0.065, 0.05), (XF - 0.002, 0.07, 0.15), (XF - 0.002, 0.063, 0.26)], 0.006, M["noir"], parent=rt)
    E["guides"] = [o, o2]
    # ---------------- injection common rail
    E["injecteurs"] = []
    for x in XS:
        inj = vide("Injecteur", (x, 0, ZT + 0.01), rt)
        cylindre("CorpsInj", (0, 0, 0.06), 0.0085, 0.11, M["acier"], 20, parent=inj)
        cylindre("BobineInj", (0, 0, 0.12), 0.012, 0.025, M["noir"], 20, parent=inj)
        o = boite("Connecteur", -0.006, 0.006, -0.02, 0.0, 0.123, 0.137, M["noir"], parent=inj); bev(o, 0.002)
        cylindre("Bride", (0, 0, 0.09), 0.014, 0.004, M["vis"], 20, parent=inj)
        E["injecteurs"].append(inj)
    ZR = ZT + 0.13
    E["rail"] = vide("Rail", (0, 0, 0), rt)
    cylindre("RampeCommune", (0.0, 0.135, ZR), 0.012, 0.36, M["acier"], 24, axe="X", parent=E["rail"])
    for x in XS:
        cylindre("Raccord", (x, 0.135, ZR + 0.012), 0.007, 0.012, M["acier"], 6, parent=E["rail"])
    cylindre("CapteurRail", (0.19, 0.135, ZR), 0.009, 0.03, M["noir"], 16, axe="X", parent=E["rail"])
    E["hp"] = []
    for x in XS:
        E["hp"].append(tuyau("LigneHP", [(x, 0.135, ZR + 0.014), (x, 0.12, ZR + 0.05), (x, 0.05, ZR + 0.05), (x, 0.012, ZT + 0.12), (x, 0.009, ZT + 0.1)],
                             0.0032, M["acier"], parent=rt))
    E["pompe_hp"] = vide("PompeHP", (0.17, 0.15, 0.17), rt)
    cylindre("CorpsPompe", (0, 0, 0), 0.03, 0.07, M["alu_u"], 32, axe="X", parent=E["pompe_hp"])
    cylindre("TetePompe", (0.02, 0, 0.035), 0.012, 0.03, M["acier"], 6, parent=E["pompe_hp"])
    E["hp"].append(tuyau("LigneHPPompe", [(0.19, 0.15, 0.205), (0.2, 0.15, ZR - 0.02), (0.18, 0.135, ZR)], 0.0035, M["acier"], parent=rt))
    E["faisceau"] = tuyau("Faisceau", [(-0.2, 0.06, ZT + 0.16), (-0.13, 0.03, ZT + 0.165), (-0.04, 0.03, ZT + 0.165), (0.05, 0.03, ZT + 0.165), (0.14, 0.03, ZT + 0.165), (0.21, 0.08, ZT + 0.14)],
                          0.006, M["noir_m"], parent=rt)
    # ---------------- refroidissement / lubrification
    E["pompe_eau"] = vide("PompeEau", (XF + 0.02, -0.06, 0.12), rt)
    o = cylindre("CorpsPompeEau", (0, 0, 0), 0.045, 0.03, M["alu"], 40, axe="X", parent=E["pompe_eau"]); bev(o, 0.003)
    for k in range(6):
        a = TAU * k / 6
        boulon("VisPompe", (0.015, 0.038 * math.cos(a), 0.038 * math.sin(a)), 0.004, 0.004, M["vis"], parent=E["pompe_eau"], axe="X")
    E["thermostat"] = tuyau("DuriteEau", [(XF, -0.06, 0.16), (XF + 0.03, -0.1, 0.22), (XF + 0.01, -0.12, 0.33)], 0.017, M["caoutchouc"], parent=rt)
    E["carter"] = vide("CarterHuile", (0, 0, 0), rt)
    o = boite("Cuvette", -0.19, 0.19, -0.105, 0.105, -0.17, -0.065, M["acier_f"], parent=E["carter"]); bev(o, 0.012, 3)
    o = boite("BrideCarter", -0.207, 0.207, -0.114, 0.114, -0.072, -0.065, M["acier_f"], parent=E["carter"]); bev(o, 0.002)
    for k in range(10):
        x = -0.19 + 0.38 * k / 9
        for y in (-0.109, 0.109):
            cylindre("VisCarter", (x, y, -0.0735), 0.004, 0.003, M["vis"], 6, parent=E["carter"])
    cylindre("Bouchon", (0.1, 0, -0.172), 0.008, 0.006, M["vis"], 6, parent=E["carter"])
    E["filtre"] = vide("FiltreHuile", (0.02, 0.15, 0.0), rt)
    o = cylindre("Cartouche", (0, 0, 0), 0.036, 0.07, M["bleu_f"], 40, axe="Y", parent=E["filtre"]); bev(o, 0.004, 3)
    for k in range(16):
        a = TAU * k / 16
        boite("Strie", -0.0015, 0.0015, 0.02, 0.035, -0.0015, 0.0015, M["bleu_f"], parent=E["filtre"]).rotation_euler = (0, a, 0)
    E["jauge"] = tuyau("Jauge", [(-0.12, -0.1, 0.0), (-0.13, -0.115, 0.2), (-0.13, -0.12, ZT + 0.12)], 0.004, M["acier"], parent=rt)
    E["jauge_p"] = cylindre("PoigneeJauge", (-0.13, -0.12, ZT + 0.13), 0.012, 0.015, M["jaune_p"], 6, parent=rt)
    # ---------------- turbo + collecteur
    E["collecteur"] = []
    for x in XS:
        E["collecteur"].append(tuyau("Collecteur", [(x, -0.095, ZT + 0.03), (x, -0.13, ZT + 0.03), (x * 0.5 + 0.0, -0.16, ZT - 0.0), (0.0, -0.17, ZT - 0.03)],
                                     0.016, M["turbo_f"], parent=rt))
    o = boite("BoucliersChaleur", -0.17, 0.17, -0.19, -0.185, ZT - 0.05, ZT + 0.07, M["bouclier"], parent=rt); bev(o, 0.004)
    for k in range(9):
        cylindre("Perfo", (-0.16 + 0.04 * k, -0.1905, ZT + 0.01), 0.008, 0.002, M["acier_f"], 16, axe="Y", parent=o)
    E["bouclier"] = o
    tb = vide("Turbo", (0.0, -0.22, ZT - 0.04), rt); E["turbo"] = tb
    tr = tube("CarterTurbine", 0.03, 0.048, 0.05, M["turbo_f"], (0.03, 0, 0), 40, axe="X", parent=tb)
    sphere("VoluteTurbine", (0.03, -0.035, 0.0), 0.04, M["turbo_f"], 3, parent=tb).scale = (0.7, 1.0, 1.1)
    cylindre("Cartouche", (-0.02, 0, 0), 0.026, 0.05, M["acier_f"], 32, axe="X", parent=tb)
    tube("CarterCompresseur", 0.032, 0.055, 0.045, M["alu"], (-0.065, 0, 0), 48, axe="X", parent=tb)
    sphere("VoluteCompr", (-0.065, 0.0, -0.045), 0.04, M["alu"], 3, parent=tb).scale = (0.75, 1.2, 0.8)
    tube("EntreeCompr", 0.03, 0.036, 0.04, M["alu"], (-0.105, 0, 0), 48, axe="X", parent=tb)
    E["roue_compr"] = vide("RoueCompr", (-0.09, 0, 0), tb)
    cylindre("Ogive", (0, 0, 0), 0.008, 0.03, M["acier"], 20, axe="X", parent=E["roue_compr"], r_haut=0.003).rotation_euler = (0, -math.pi / 2, 0)
    for k in range(10):
        pl = boite("Aube", -0.012, 0.012, -0.0008, 0.0008, 0.004, 0.029, M["alu_u"], parent=E["roue_compr"])
        pl.rotation_mode = "XYZ"; pl.rotation_euler = (TAU * k / 10, 0, R(28))
    tuyau("DescenteTurbo", [(0.06, -0.22, ZT - 0.04), (0.1, -0.22, ZT - 0.08), (0.12, -0.2, -0.05), (0.12, -0.18, -0.2)], 0.024, M["acier_f"], parent=tb.parent)
    E["air_tuyaux"] = [
        tuyau("SortieCompr", [(-0.065, -0.22, ZT - 0.1), (-0.12, -0.25, ZT - 0.16), (-0.22, -0.3, ZT - 0.2), (-0.32, -0.36, ZT - 0.15)], 0.022, M["noir_m"], parent=rt),
        tuyau("EntreeAir", [(-0.125, -0.22, ZT - 0.04), (-0.2, -0.22, ZT - 0.0), (-0.28, -0.15, ZT + 0.05)], 0.03, M["noir_m"], parent=rt),
        tuyau("RetourIC", [(-0.32, -0.36, 0.1), (-0.3, -0.2, ZT + 0.2), (-0.25, 0.05, ZT + 0.2), (-0.21, 0.17, ZT + 0.09)], 0.022, M["noir_m"], parent=rt)]
    ic = vide("Intercooler", (-0.38, -0.36, ZT - 0.08), rt); E["intercooler"] = ic
    o = boite("NoyauIC", -0.03, 0.03, -0.14, 0.14, -0.09, 0.09, M["alu_u"], parent=ic)
    for k in range(18):
        boite("AiletteIC", -0.031, 0.031, -0.135 + 0.0158 * k, -0.134 + 0.0158 * k, -0.085, 0.085, M["acier_f"], parent=ic)
    for sgn in (-1, 1):
        o = boite("BoiteIC", -0.035, 0.035, sgn * 0.14 - 0.02 * (sgn < 0), sgn * 0.14 + 0.02 * (sgn > 0), -0.095, 0.095, M["noir"], parent=ic); bev(o, 0.008, 3)
    ic.rotation_euler = (0, 0, R(90))
    # ---------------- collecteur d'admission (plastique)
    E["admission"] = vide("Admission", (0, 0, 0), rt)
    for x in XS:
        tuyau("Pipe", [(x, 0.093, ZT + 0.03), (x, 0.13, ZT + 0.035), (x, 0.17, ZT + 0.0), (x, 0.17, ZT - 0.05)], 0.018, M["noir"], parent=E["admission"])
    o = cylindre("Plenum", (0, 0.17, ZT - 0.04), 0.035, 0.4, M["noir"], 32, axe="X", parent=E["admission"])
    o = cylindre("Papillon", (0.21, 0.17, ZT - 0.04), 0.03, 0.035, M["alu_u"], 32, axe="X", parent=E["admission"])
    cylindre("MoteurPapillon", (0.215, 0.17, ZT - 0.0), 0.015, 0.03, M["noir"], 20, parent=E["admission"])
    # ---------------- accessoires + courroie
    XB = XF + 0.032
    E["carter_distri"] = vide("CarterDistri", (0, 0, 0), rt)
    poly = hull2([(c[0], c[1]) for c in cercle(0, 0, 0.05, 20)] + cercle(YI, ZC, 0.065, 20) + cercle(YE, ZC, 0.065, 20))
    o = profil_x("CouvercleDistri", poly, XF + 0.012, XF + 0.022, M["alu"], parent=E["carter_distri"]); bev(o, 0.004, 3)
    for (y, z) in poly[::3]:
        cylindre("VisDistri", (XF + 0.023, y * 0.92, z * 0.92 + 0.0), 0.0035, 0.003, M["vis"], 6, axe="X", parent=E["carter_distri"])
    pul = [(0.0, 0.0, 0.07, "Damper"), (0.15, 0.05, 0.03, "Alternateur"), (0.12, -0.09, 0.055, "Clim"), (-0.06, 0.12, 0.04, "PoulieEau"), (0.06, 0.2, 0.028, "Tendeur")]
    E["poulies"] = []
    for (y, z, r, nm) in pul:
        E["poulies"].append((r, poulie(nm, r, 0.022, M["acier_f"] if nm != "Tendeur" else M["alu_u"], (XB, y, z), rt)))
    E["alternateur"] = vide("Alternateur", (XF - 0.04, 0.15, 0.05), rt)
    o = cylindre("CorpsAlt", (0, 0, 0), 0.058, 0.11, M["alu"], 48, axe="X", parent=E["alternateur"]); bev(o, 0.004)
    for k in range(18):
        a = TAU * k / 18
        boite("FenteAlt", -0.03, 0.03, -0.002, 0.002, 0.054, 0.06, M["noir"], parent=E["alternateur"]).rotation_euler = (a, 0, 0)
    cylindre("BorneAlt", (-0.06, 0.03, 0.03), 0.006, 0.012, M["cuivre"], 6, axe="X", parent=E["alternateur"])
    E["clim"] = vide("Compresseur", (XF - 0.06, 0.12, -0.09), rt)
    o = cylindre("CorpsClim", (0, 0, 0), 0.06, 0.15, M["alu_u"], 48, axe="X", parent=E["clim"]); bev(o, 0.005)
    tuyau("TuyauClim", [(-0.02, 0.0, 0.06), (0.0, -0.02, 0.1), (-0.05, -0.05, 0.12)], 0.006, M["alu_u"], parent=E["clim"])
    chemin_c, _ = boucle_chemin([(y, z, r + 0.002) for (y, z, r, _) in pul], 200)
    E["courroie"] = lien_chemin("Courroie", chemin_c, XB, M["caoutchouc"], rt, maillon=False, larg=0.02, ep=0.004)
    # ---------------- caches
    E["cache_soup"] = vide("CacheCulbuteurs", (0, 0, 0), rt)
    o = boite("CacheCorps", -0.2, 0.2, -0.088, 0.088, ZT + 0.085, ZT + 0.12, M["noir"], parent=E["cache_soup"]); bev(o, 0.012, 3)
    for x in XS:
        cylindre("PassageInj", (x, 0, ZT + 0.121), 0.016, 0.002, M["noir_m"], 24, parent=E["cache_soup"])
    cylindre("BouchonHuile", (0.12, -0.04, ZT + 0.125), 0.02, 0.012, M["jaune_p"], 24, parent=E["cache_soup"])
    E["cache_moteur"] = vide("CacheMoteur", (0, 0, 0), rt)
    o = boite("CacheDessus", -0.22, 0.2, -0.13, 0.16, ZT + 0.17, ZT + 0.215, M["noir_m"], parent=E["cache_moteur"])
    bev(o, 0.014, 4); figer(o); lisse(o)
    o.scale = (1.0, 1.0, 1.0)
    for k in range(5):
        boite("Rainure", -0.18 + 0.03 * k, -0.17 + 0.03 * k, -0.1, 0.12, ZT + 0.213, ZT + 0.218, M["noir"], parent=E["cache_moteur"])
    texte3d("Marque", "2.0 DIESEL", 0.026, M["texte_c"], (0.07, 0.01, ZT + 0.217), rot=(0, 0, 0), parent=E["cache_moteur"])
    for (x, y) in ((-0.15, -0.09), (0.15, -0.09), (-0.15, 0.12), (0.15, 0.12)):
        cylindre("Silentbloc", (x, y, ZT + 0.165), 0.008, 0.01, M["caoutchouc"], 16, parent=E["cache_moteur"])
    # supports moteur
    E["supports"] = []
    for (x, y) in ((0.214, 0.06), (-0.217, -0.06)):
        sp = vide("SupportMoteur", (x + (0.03 if x > 0 else -0.03), y, 0.15), rt)
        o = boite("PatteSupport", -0.025, 0.025, -0.04, 0.04, -0.03, 0.03, M["acier_f"], parent=sp); bev(o, 0.003)
        cylindre("SilentSupport", (0, 0, 0.045), 0.03, 0.03, M["caoutchouc"], 24, parent=sp)
        E["supports"].append(sp)
    # chemises d'eau (vue rayons X)
    E["eau"] = [tube("ChemiseEau", 0.047, 0.058, 0.15, m_eau, (x, 0, DZ - 0.085), 40, parent=rt) for x in XS] if not final else []
    # flashs de combustion, jets d'injection, air comprime
    E["flash"], E["jet"], E["lum"] = [], [], []
    if not final:
        for i, x in enumerate(XS):
            fl = sphere("Explosion", (x, 0, DZ - 0.01), RB * 0.95, M["flamme"], 3, parent=rt); fl.scale = (0, 0, 0); E["flash"].append(fl)
            ld = bpy.data.lights.new("LumExplo", "POINT"); ld.color = (1.0, 0.5, 0.15); ld.energy = 0; ld.shadow_soft_size = 0.02
            lo = bpy.data.objects.new("LumExplo", ld); col().objects.link(lo); lo.parent = rt; lo.location = (x, -0.12, DZ)
            E["lum"].append(ld)
            jt = vide("Jet", (x, 0, ZT + 0.004), rt)
            for k in range(7):
                a = TAU * k / 7
                c = cylindre("Spray", (0, 0, 0), 0.0045, 0.03, M["spray"], 10, parent=jt, r_haut=0.0003)
                c.rotation_euler = (R(115), 0, a); c.rotation_mode = "ZXY"
                c.location = (0.012 * math.cos(a), 0.012 * math.sin(a), -0.006)
            jt.scale = (0, 0, 0); E["jet"].append(jt)
    return E

E = construire("Moteur")
EF = construire("MoteurFinal", final=True)

# ------------------------------------------------------------------ pose du moteur a l'instant t (cinematique)
def poser_moteur(D, th, fr, cames=True):
    for i in range(4):
        a = th + PHI[i]
        p = D["pistons"][i]; p.location.z = z_piston(a); p.keyframe_insert("location", index=2, frame=fr)
        b = D["bielles"][i]
        b.location = (XS[i], RV * math.sin(a), RV * math.cos(a)); b.rotation_euler = (math.asin(RV * math.sin(a) / LB), 0, 0)
        b.keyframe_insert("location", frame=fr); b.keyframe_insert("rotation_euler", frame=fr)
    D["vil"].rotation_euler = (-th, 0, 0); D["vil"].keyframe_insert("rotation_euler", frame=fr)
    if cames:
        for (i, typ, v) in D["soupapes"]:
            pp = (th - FEU[i]) % (2 * TAU)
            c = 1.5 * math.pi if typ == "E" else 2.5 * math.pi
            d = pp - c
            lift = 0.0045 * max(0.0, math.cos(d * 0.85)) ** 2 if abs(d) < math.pi / 1.7 else 0.0
            v.location.z = -lift; v.keyframe_insert("location", index=2, frame=fr)
        for (typ, ac, lobes) in D["cames"]:
            ac.rotation_euler = (-th / 2, 0, 0); ac.keyframe_insert("rotation_euler", frame=fr)
            if fr == 1:
                for (i, lb) in lobes:
                    c = 1.5 * math.pi if typ == "E" else 2.5 * math.pi
                    lb.rotation_euler = ((FEU[i] + c) / 2, 0, 0)
    for (r, pu) in D["poulies"]:
        pu.rotation_euler = (-th * 0.07 / r, 0, 0); pu.keyframe_insert("rotation_euler", frame=fr)
    D["chaine"].location.x = 0.0
    if "roue" in D:
        pass

# ------------------------------------------------------------------ la voiture moderne
CAR = vide("Voiture", (2.9, 2.3, 0)); CAR.rotation_euler = (0, 0, R(50))
def superellipse(W, zb, zt, n=40, e=3.2, plat=0.0):
    zc, H = (zb + zt) / 2, (zt - zb) / 2; pts = []
    for k in range(n):
        a = TAU * k / n; c, sn = math.cos(a), math.sin(a)
        y = W * math.copysign(abs(c) ** (2 / e), c)
        z = zc + H * math.copysign(abs(sn) ** (2 / e), sn)
        if sn > 0: y *= 1.0 - plat * abs(sn) ** 2
        pts.append((y, z))
    return pts
def loft(nom, stations, m, parent, n=40, e=3.2, sub=2, fermer=True):
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); rows = []
    for (x, W, zb, zt, plat) in stations:
        rows.append([bm.verts.new((x, y, z)) for (y, z) in superellipse(W, zb, zt, n, e, plat)])
    for i in range(len(rows) - 1):
        for k in range(n):
            bm.faces.new([rows[i][k], rows[i][(k + 1) % n], rows[i + 1][(k + 1) % n], rows[i + 1][k]])
    if fermer:
        bm.faces.new(list(reversed(rows[0]))); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent)
    if sub:
        sd = ob.modifiers.new("sub", "SUBSURF"); sd.levels = sub; sd.render_levels = sub
    return lisse(ob)
# caisse basse : (x, demi-largeur, z bas, z haut, retrecissement du haut)
caisse = loft("Caisse", [(-2.23, 0.72, 0.3, 0.64, 0.1), (-2.19, 0.83, 0.24, 0.75, 0.08), (-2.09, 0.89, 0.21, 0.81, 0.08), (-1.8, 0.9, 0.2, 0.86, 0.08),
                         (-1.2, 0.91, 0.2, 0.93, 0.08), (-0.6, 0.91, 0.2, 0.99, 0.1), (0.5, 0.9, 0.2, 1.03, 0.12), (1.5, 0.89, 0.22, 1.04, 0.13),
                         (1.98, 0.86, 0.26, 1.02, 0.15), (2.13, 0.8, 0.3, 0.98, 0.18)], MC["caisse"], CAR, 56, 4.0)
figer(caisse)
coupes = [boite("COUPE", -2.09, -0.68, -0.73, 0.73, 0.43, 2.0, parent=CAR)]
for x in (-1.36, 1.38):
    for sg in (-1, 1):
        c = cylindre("COUPE", (x, sg * 0.86, 0.36), 0.39, 0.4, None, 48, axe="Y", parent=CAR); coupes.append(c)
percer(caisse, coupes)
cab = loft("Habitacle", [(-0.62, 0.8, 0.98, 1.06, 0.3), (-0.2, 0.76, 0.98, 1.3, 0.35), (0.3, 0.74, 0.98, 1.44, 0.35), (1.2, 0.72, 0.98, 1.45, 0.35),
                         (1.75, 0.7, 0.98, 1.36, 0.35), (2.02, 0.66, 0.96, 1.12, 0.3)], MC["vitre"], CAR, 40, 3.0)
toit = loft("Toit", [(0.05, 0.62, 1.38, 1.455, 0.4), (0.5, 0.66, 1.4, 1.465, 0.4), (1.3, 0.64, 1.4, 1.465, 0.4), (1.7, 0.6, 1.36, 1.405, 0.4)], MC["caisse"], CAR, 32, 3.0)
for sg in (-1, 1):
    tuyau("Montant", [(-0.62, sg * 0.78, 1.02), (-0.2, sg * 0.75, 1.27), (0.15, sg * 0.69, 1.41)], 0.03, MC["noir"], parent=CAR)
    tuyau("MontantB", [(0.75, sg * 0.75, 1.0), (0.75, sg * 0.72, 1.43)], 0.025, MC["noir"], parent=CAR)
    tuyau("Retro", [(-0.45, sg * 0.86, 1.03), (-0.47, sg * 1.02, 1.07)], 0.035, MC["caisse"], parent=CAR)
    for x in (-0.15, 1.0):
        boite("Poignee", x - 0.08, x + 0.08, sg * 0.905 - 0.01, sg * 0.905 + 0.01, 0.86, 0.88, MC["chrome"], parent=CAR)
    boite("PhareLed", -2.255, -2.2, sg * 0.52 - 0.2, sg * 0.52 + 0.2, 0.7, 0.715, MC["led"], parent=CAR)
    o = boite("BlocOptique", -2.25, -2.15, sg * 0.52 - 0.22, sg * 0.52 + 0.22, 0.62, 0.7, MC["noir"], parent=CAR); bev(o, 0.01, 2)
    cylindre("Projecteur", (-2.25, sg * 0.45, 0.66), 0.03, 0.02, MC["chrome"], 24, axe="X", parent=CAR)
    boite("FeuArriereLed", 2.08, 2.13, sg * 0.45 - 0.25, sg * 0.45 + 0.25, 0.86, 0.9, MC["feu"], parent=CAR)
boite("BandeauArriere", 2.1, 2.13, -0.25, 0.25, 0.875, 0.885, MC["feu"], parent=CAR)
o = boite("Calandre", -2.24, -2.14, -0.42, 0.42, 0.4, 0.6, MC["noir"], parent=CAR); bev(o, 0.02, 3)
for k in range(5):
    boite("LameCalandre", -2.245, -2.235, -0.4, 0.4, 0.42 + 0.04 * k, 0.43 + 0.04 * k, MC["chrome"] if k == 2 else MC["baie"], parent=CAR)
boite("Bouclier", -2.25, -2.12, -0.75, 0.75, 0.24, 0.34, MC["noir"], parent=CAR)
boite("Diffuseur", 2.08, 2.18, -0.7, 0.7, 0.24, 0.34, MC["noir"], parent=CAR)
# roues : jantes 18" multi-branches, freins
for x in (-1.36, 1.38):
    for sg in (-1, 1):
        w = vide("Roue", (x, sg * 0.79, 0.34), CAR)
        tube("Pneu", 0.245, 0.34, 0.225, MC["pneu"], (0, 0, 0), 64, axe="Y", parent=w)
        tube("Jante", 0.225, 0.246, 0.2, MC["jante"], (0, 0, 0), 64, axe="Y", parent=w)
        cylindre("FondJante", (0, -sg * 0.02, 0), 0.226, 0.01, MC["baie"], 48, axe="Y", parent=w)
        cylindre("Disque", (0, -sg * 0.0, 0), 0.17, 0.025, MC["disque"], 48, axe="Y", parent=w)
        o = boite("Etrier", -0.05, 0.05, -0.03, 0.03, 0.1, 0.19, MC["etrier"], parent=w); o.rotation_euler = (0, R(40), 0); bev(o, 0.01, 2)
        for k in range(10):
            a = TAU * k / 10
            o = boite("Branche", -0.012, 0.012, sg * 0.09 - 0.012, sg * 0.09 + 0.012, 0.04, 0.226, MC["jante"], parent=w)
            o.rotation_euler = (0, a + (0.12 if k % 2 else -0.12), 0)
        cylindre("Cache", (0, sg * 0.1, 0), 0.045, 0.012, MC["noir"], 24, axe="Y", parent=w)
# baie moteur
boite("FondBaie", -2.09, -0.68, -0.73, 0.73, 0.4, 0.44, MC["baie"], parent=CAR)
boite("Tablier", -0.75, -0.68, -0.72, 0.72, 0.24, 0.98, MC["baie"], parent=CAR)
for sg in (-1, 1):
    boite("PassageRoue", -2.06, -0.7, sg * 0.72 - 0.03 * (sg > 0), sg * 0.72 + 0.03 * (sg < 0), 0.36, 0.86, MC["baie"], parent=CAR)
    cylindre("TourAmort", (-1.36, sg * 0.6, 0.8), 0.08, 0.12, MC["baie"], 24, parent=CAR)
boite("Traverse", -2.06, -1.98, -0.72, 0.72, 0.5, 0.82, MC["baie"], parent=CAR)
o = boite("Batterie", -1.12, -0.86, 0.38, 0.6, 0.8, 0.98, MC["noir"], parent=CAR); bev(o, 0.008)
cylindre("BorneBat", (-1.07, 0.42, 0.99), 0.012, 0.02, MC["chrome"], 12, parent=CAR)
o = cylindre("BocalLR", (-1.85, -0.55, 0.85), 0.07, 0.16, MC["bocal"], 32, parent=CAR)
cylindre("BouchonLR", (-1.85, -0.55, 0.94), 0.04, 0.025, MC["noir"], 24, parent=CAR)
cylindre("LiquideRose", (-1.85, -0.55, 0.83), 0.066, 0.1, MC["rose"], 32, parent=CAR)
o = boite("BoiteAir", -1.0, -0.78, -0.6, -0.3, 0.8, 0.95, MC["noir"], parent=CAR); bev(o, 0.02, 3)
o = boite("Radiateur", -2.04, -1.98, -0.6, 0.6, 0.35, 0.78, MC["baie"], parent=CAR)
# capot (ouvert)
capot = vide("Capot", (-0.7, 0, 1.0), CAR)
ho = boite("CapotTole", -1.38, 0.0, -0.74, 0.74, -0.012, 0.012, MC["caisse"], parent=capot); bev(ho, 0.012, 3)
boite("Doublure", -1.3, -0.08, -0.66, 0.66, -0.03, -0.012, MC["baie"], parent=capot)
cle(capot, "rotation_euler", 0, (0, R(68), 0))
tuyau("Bequille", [(-1.95, 0.55, 0.82), (-0.98, 0.55, 1.6)], 0.006, MC["chrome"], parent=CAR)
# moteur final dans la baie (transversal)
EF["root"].parent = CAR
EF_POS = Vector((-1.36, 0.05, 0.62)); EF_HAUT = EF_POS + Vector((0, 0, 1.25))
EF["root"].location = EF_POS; EF["root"].rotation_euler = (0, 0, R(90))
bpy.context.view_layer.update()
BAIE = CAR.matrix_world @ Vector((-1.36, 0.0, 0.85))
# palan qui descend le moteur
palan = vide("Palan", (0, 0, 0), CAR)
for (dx, dy) in ((0.18, 0.12), (-0.18, -0.12), (0.18, -0.12), (-0.18, 0.12)):
    courbe("ChainePalan", [(-1.36 + dx, 0.05 + dy, 0.95), (-1.36, 0.05, 1.7)], 0.004, M["acier_f"], parent=palan)
courbe("ChainePalanH", [(-1.36, 0.05, 1.7), (-1.36, 0.05, 4.0)], 0.006, M["acier_f"], parent=palan)
cylindre("CrochetPalan", (-1.36, 0.05, 1.72), 0.03, 0.06, M["jaune"], 16, parent=palan)
# durites de raccordement (connect everything)
raccords = [tuyau("Raccord", [(-1.95, 0.3, 0.6), (-1.8, 0.25, 0.75), (-1.62, 0.18, 0.78)], 0.02, MC["noir"], parent=CAR),
            tuyau("Raccord", [(-1.95, -0.3, 0.55), (-1.75, -0.28, 0.6), (-1.6, -0.2, 0.68)], 0.02, MC["noir"], parent=CAR),
            tuyau("Raccord", [(-0.92, -0.45, 0.85), (-1.05, -0.3, 0.95), (-1.2, -0.2, 0.98)], 0.035, MC["noir"], parent=CAR),
            tuyau("CableBat", [(-1.0, 0.45, 0.99), (-1.1, 0.35, 1.02), (-1.25, 0.25, 0.92)], 0.008, M["cuivre"], parent=CAR)]

# ------------------------------------------------------------------ fonderie : moule de sable + creuset
mou = vide("Moule", (0, 0, 0))
pl = boite("TableCoulee", -0.5, 0.5, -0.4, 0.4, Z0 - 0.2, Z0 - 0.17, M["acier_f"], parent=mou); bev(pl, 0.005)
for (x, y) in ((-0.45, -0.35), (0.45, -0.35), (-0.45, 0.35), (0.45, 0.35)):
    boite("PiedTable", x - 0.025, x + 0.025, y - 0.025, y + 0.025, 0, Z0 - 0.2, M["acier_f"], parent=mou)
moitie = []
for sg in (-1, 1):
    h = vide("DemiMoule", (0, 0, 0), mou)
    o = boite("Sable", -0.27, 0.27, 0 if sg > 0 else -0.2, 0.2 if sg > 0 else 0, Z0 - 0.17, Z0 + 0.3, M["sable"], parent=h); bev(o, 0.006)
    for (x0, x1, z0, z1) in ((-0.28, 0.28, Z0 - 0.17, Z0 - 0.14), (-0.28, 0.28, Z0 + 0.27, Z0 + 0.3)):
        boite("Chassis", x0, x1, (0.0 if sg > 0 else -0.205), (0.205 if sg > 0 else 0.0), z0, z1, M["acier_f"], parent=h)
    moitie.append((sg, h))
cylindre("Entonnoir", (0.17, 0.0, Z0 + 0.305), 0.04, 0.012, M["fonte"], 24, parent=moitie[1][1])
cru = vide("Creuset", (0.32, 0.0, Z0 + 0.62))
o = tube("Poche", 0.1, 0.115, 0.22, M["creuset"], (0, 0, 0), 48, parent=cru); bev(o, 0.003)
cylindre("FondPoche", (0, 0, -0.105), 0.115, 0.012, M["creuset"], 40, parent=cru)
cylindre("Bain", (0, 0, 0.07), 0.1, 0.01, M["metal_l"], 40, parent=cru)
boite("Bec", -0.15, -0.1, -0.025, 0.025, 0.095, 0.11, M["creuset"], parent=cru)
for sg in (-1, 1):
    cylindre("Tourillon", (0, sg * 0.125, 0.02), 0.015, 0.03, M["acier_f"], 12, axe="Y", parent=cru)
courbe("Anse", [(0, -0.13, 0.02), (0, -0.14, 0.5), (0, 0.14, 0.5), (0, 0.13, 0.02)], 0.01, M["acier_f"], parent=cru)
courbe("ChaineGrue", [(0, 0, 0.5), (0, 0, 3.5)], 0.008, M["acier_f"], parent=cru)
coulee = cylindre("Coulee", (0.17, 0.0, Z0 + 0.5), 0.013, 0.4, M["metal_l"], 16)
lum_c = bpy.data.lights.new("LumCoulee", "POINT"); lum_c.color = (1.0, 0.5, 0.15); lum_c.energy = 0; lum_c.shadow_soft_size = 0.1
lco = bpy.data.objects.new("LumCoulee", lum_c); col().objects.link(lco); lco.location = (0.1, -0.35, Z0 + 0.45)

# ------------------------------------------------------------------ hologramme (copie fil de fer du moteur fini)
def visibilite(ob, intervalles):
    for o in [ob] + list(ob.children_recursive):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        for (a, b) in intervalles:
            o.hide_render = False; o.keyframe_insert("hide_render", frame=max(1, f(a)))
            if b is not None:
                o.hide_render = True; o.keyframe_insert("hide_render", frame=f(b))
        for fc in _fcurves(o):
            if fc.data_path == "hide_render":
                for k in fc.keyframe_points: k.interpolation = "CONSTANT"
bpy.context.view_layer.update()
INV_EF = EF["root"].matrix_world.inverted()
fant = vide("Hologramme", (0, 0, Z0))
for o in EF["root"].children_recursive:
    if o.type not in ("MESH", "CURVE") or o.hide_render:
        continue
    if o.type == "CURVE":
        me = o.to_mesh().copy(); o.to_mesh_clear()
    else:
        me = o.data.copy()
    g = bpy.data.objects.new("Fantome", me); col().objects.link(g)
    g.data.materials.clear(); g.data.materials.append(M["fantome"])
    g.matrix_world = INV_EF @ o.matrix_world
    g.parent = fant; g.matrix_parent_inverse = Matrix.Identity(4)
    w = g.modifiers.new("fil", "WIREFRAME"); w.thickness = 0.0012
fant.matrix_world = Matrix.Translation((0, 0, Z0))
fant.scale = (1.6, 1.6, 1.6)
cle(fant, "rotation_euler", t_but - 0.2, (0, 0, R(-30))); cle(fant, "rotation_euler", t_pb + 0.2, (0, 0, R(40)))
visible(fant, t_but - 0.1, t_pb + 0.15)
cle(fant, "scale", t_pb - 0.35, (1.6, 1.6, 1.6)); cle(fant, "scale", t_pb + 0.1, (0, 0, 0), "BACK", "EASE_IN")

# ------------------------------------------------------------------ chronologie du moteur de l'histoire
rt = E["root"]; rt.location = (0, 0, Z0)
for o in rt.children:
    o.hide_render = True
def apres(ob, t, t_off=None):
    montrer(ob, t, t_off)
T_FIN_STAND = t_car + 0.02
# fonderie : le bloc apparait rouge dans le moule
for ob in E["bloc"] + E["deck"]:
    montrer(ob, t_piece - 0.3, T_FIN_STAND)
visibilite(mou, [(t_pb - 0.1, t_block + 1.6)])
visibilite(cru, [(t_pb - 0.1, t_block + 0.4)])
cle(cru, "rotation_euler", t_pour - 0.3, (0, 0, 0)); cle(cru, "rotation_euler", t_pour + 0.5, (0, R(-62), 0))
cle(cru, "rotation_euler", t_piece - 0.4, (0, R(-62), 0)); cle(cru, "rotation_euler", t_piece + 0.2, (0, 0, 0))
cle(cru, "location", t_piece + 0.2, (0.32, 0.0, Z0 + 0.62)); cle(cru, "location", t_block + 0.4, (0.6, 0.6, Z0 + 2.4))
coulee.scale = (0, 0, 0)
cle(coulee, "scale", t_pour + 0.3, (0, 0, 0)); cle(coulee, "scale", t_pour + 0.5, (1, 1, 1)); cle(coulee, "scale", t_piece - 0.45, (1, 1, 1)); cle(coulee, "scale", t_piece - 0.3, (0, 0, 0))
lum_c.keyframe_insert("energy", frame=f(t_pour + 0.3)); lum_c.energy = 25; lum_c.keyframe_insert("energy", frame=f(t_pour + 0.6))
lum_c.keyframe_insert("energy", frame=f(t_piece + 0.6)); lum_c.energy = 0; lum_c.keyframe_insert("energy", frame=f(t_soft))
for (sg, h) in moitie:
    cle(h, "location", t_piece - 0.1, (0, 0, 0)); cle(h, "location", t_piece + 0.5, (0, sg * 0.55, 0), "CUBIC", "EASE_IN_OUT")
    cle(h, "location", t_block + 0.6, (0, sg * 0.55, 0)); cle(h, "location", t_block + 1.5, (0, sg * 0.75, -1.6), "CUBIC", "EASE_IN")
# bloc : rouge incandescent puis refroidi
for m_ in (m_bloc,):
    es = P(m_).inputs["Emission Strength"]
    cle_input(es, 0, 6.0); cle_input(es, t_piece + 0.2, 6.0); cle_input(es, t_soft - 0.2, 0.0)
# stand : le bras vient se boulonner a l'arriere du bloc
visibilite(st, [(0, None)])
montrer(bras_st, t_block + 1.0, T_FIN_STAND)
cle(bras_st, "location", t_block + 1.0, (-0.4, 0, Z0)); cle(bras_st, "location", t_block + 1.6, (0, 0, Z0), "CUBIC", "EASE_OUT")
# chemises : usure (rayures rouges) puis chemises fonte pressees
for k, ob in enumerate(E["chemises"]):
    arrive(ob, t_press - 0.1 + 0.25 * k, 0.45, (0, 0, 0.35), T_FIN_STAND)
fantome_piston = vide("PistonUsure", (XS[1], 0, Z0 + 0.15))
cylindre("PistonUsureCorps", (0, 0, 0), RB - 0.0004, 0.05, M["alu_u"], 48, parent=fantome_piston)
visible(fantome_piston, t_rub - 0.2, t_press - 0.1)
for k in range(int((t_press - t_rub) / 0.25) + 2):
    cle(fantome_piston, "location", t_rub - 0.2 + 0.25 * k, (XS[1], 0, Z0 + (0.08 if k % 2 else 0.19)), "SINE")
# vilebrequin : le moteur se retourne, coussinets, vilebrequin, chapeaux, vis
cle(rt, "rotation_euler", t_next + 0.2, (0, 0, 0)); cle(rt, "rotation_euler", t_spin, (math.pi, 0, 0), "CUBIC", "EASE_IN_OUT")
cle(rt, "rotation_euler", t_then - 0.1, (math.pi, 0, 0)); cle(rt, "rotation_euler", t_rings - 0.6, (TAU, 0, 0), "CUBIC", "EASE_IN_OUT")
for k, ob in enumerate(E["coussinets"]):
    arrive(ob, t_lay - 0.3 + 0.08 * k, 0.35, (0, 0, -0.12), T_FIN_STAND)
arrive(E["vil"], t_crank - 0.6, 0.9, (0, 0, -0.35), T_FIN_STAND)
for k, ob in enumerate(E["chapeaux"]):
    arrive(ob, t_bolt - 0.5 + 0.1 * k, 0.35, (0, 0, -0.2), T_FIN_STAND)
for k, ob in enumerate(E["vis_chap"]):
    visser(ob, t_bolt + 0.05 + 0.07 * k, 0.3)
    montrer(ob, t_bolt + 0.05 + 0.07 * k, T_FIN_STAND)
# huile sur les coussinets (brillance)
for ob in E["coussinets"]:
    pass
# pistons : segments puis bielle, puis les 4 glissent dans les cylindres
PRES = Vector((0, 0, 0.32))
for i in range(4):
    p, b = E["pistons"][i], E["bielles"][i]
    zp = p.location.z; bz = Vector(b.location)
    t_vis = t_rings - 0.2 if i == 0 else t_rod + 0.6 + 0.15 * i
    t_in = t_slide + 0.12 * i
    cle(p, "location", t_vis, (XS[i], 0, zp + 0.32)); cle(p, "location", t_in, (XS[i], 0, zp + 0.32))
    cle(p, "location", t_in + 0.55, (XS[i], 0, zp), "CUBIC", "EASE_OUT")
    montrer(p, t_vis, T_FIN_STAND)
    tb_ = t_rod - 0.1 if i == 0 else t_vis
    cle(b, "location", tb_, bz + Vector((0, 0, 0.32 - 0.12 * (i == 0)))); cle(b, "location", tb_ + 0.35, bz + Vector((0, 0, 0.32)), "CUBIC", "EASE_OUT")
    cle(b, "location", t_in, bz + Vector((0, 0, 0.32))); cle(b, "location", t_in + 0.55, bz, "CUBIC", "EASE_OUT")
    montrer(b, tb_, T_FIN_STAND)
    for k, sg in enumerate(E["segments"][i]):
        if i == 0:
            z = sg.location.z
            cle(sg, "location", t_rings - 0.05 + 0.25 * k, (0, 0, z + 0.06)); cle(sg, "location", t_rings + 0.2 + 0.25 * k, (0, 0, z), "CUBIC", "EASE_OUT")
            montrer(sg, t_rings - 0.05 + 0.25 * k, T_FIN_STAND)
        else:
            montrer(sg, t_vis, T_FIN_STAND)
# culasse
arrive(E["joint"], t_bolt2 - 0.15, 0.35, (0, 0, 0.25), T_FIN_STAND)
for ob in E["culasse"]:
    arrive(ob, t_bolt2 + 0.1, 0.5, (0, 0, 0.4), T_FIN_STAND)
for ob in rt.children:
    if ob.name.startswith(("PortEch", "PortAdm")):
        arrive(ob, t_bolt2 + 0.1, 0.5, (0, 0, 0.4), T_FIN_STAND)
for k, ob in enumerate(E["vis_culasse"]):
    visser(ob, t_head + 0.2 + 0.05 * k, 0.3); montrer(ob, t_head + 0.2 + 0.05 * k, T_FIN_STAND)
for k, (i, typ, v) in enumerate(E["soupapes"]):
    tv = t_sixteen + 0.03 * k
    arrive(v, tv, 0.3, (0, 0, 0.15), T_FIN_STAND)
    arrive(E["ressorts"][k], tv + 0.05, 0.3, (0, 0, 0.15), T_FIN_STAND)
for k, (typ, ac, lobes) in enumerate(E["cames"]):
    arrive(ac, t_camsh - 0.1 + 0.25 * k, 0.5, (0, 0, 0.25), T_FIN_STAND)
for k, ob in enumerate(E["chap_cames"]):
    arrive(ob, t_camsh + 0.5 + 0.03 * k, 0.3, (0, 0, 0.12), T_FIN_STAND)
# distribution
arrive(E["chaine"], t_timing - 0.05, 0.6, (0.25, 0, 0), T_FIN_STAND)
for ob in E["guides"]:
    arrive(ob, t_ties, 0.4, (0.15, 0, 0), T_FIN_STAND)
# injection
for k, ob in enumerate(E["injecteurs"]):
    arrive(ob, t_fuel - 0.3 + 0.1 * k, 0.35, (0, 0, 0.2), T_FIN_STAND)
arrive(E["rail"], t_rail - 0.15, 0.5, (0, 0.25, 0.1), T_FIN_STAND)
arrive(E["pompe_hp"], t_rail + 0.1, 0.4, (0.2, 0, 0), T_FIN_STAND)
for k, ob in enumerate(E["hp"]):
    arrive(ob, t_rail + 0.3 + 0.1 * k, 0.35, (0, 0, 0.12), T_FIN_STAND)
arrive(E["faisceau"], t_inject - 0.4, 0.4, (0, 0, 0.12), T_FIN_STAND)
txt_bar = texte3d("Texte2000", "2000 BAR", 0.035, M["texte"], (0.0, 0.2, Z0 + DZ + 0.2), rot=(R(90), 0, R(154)))
pop(txt_bar, t_two, 0.3, t_fin=t_mist - 0.3)
# refroidissement / huile
arrive(E["pompe_eau"], t_water - 0.1, 0.4, (0.2, 0, 0), T_FIN_STAND)
arrive(E["thermostat"], t_water + 0.2, 0.4, (0.15, 0, 0), T_FIN_STAND)
for k, ob in enumerate(E["eau"]):
    montrer(ob, t_coolant - 0.1 + 0.1 * k, t_want - 0.3)
arrive(E["carter"], t_oilp - 0.1, 0.5, (0, 0, -0.3), T_FIN_STAND)
arrive(E["filtre"], t_oilp + 0.25, 0.5, (0, 0.2, 0), T_FIN_STAND)
cle(E["filtre"], "rotation_euler", t_oilp + 0.25, (0, -TAU * 3, 0)); cle(E["filtre"], "rotation_euler", t_oilp + 0.75, (0, 0, 0), "CUBIC", "EASE_OUT")
arrive(E["jauge"], t_slip - 0.3, 0.4, (0, 0, 0.2), T_FIN_STAND); arrive(E["jauge_p"], t_slip - 0.3, 0.4, (0, 0, 0.2), T_FIN_STAND)
# turbo
for k, ob in enumerate(E["collecteur"]):
    arrive(ob, t_turbo - 0.4 + 0.08 * k, 0.35, (0, -0.2, 0), T_FIN_STAND)
arrive(E["turbo"], t_turbo, 0.5, (0, -0.3, 0.15), T_FIN_STAND)
arrive(E["bouclier"], t_spins - 0.4, 0.3, (0, -0.15, 0), T_FIN_STAND)
for ob in rt.children:
    if ob.name.startswith("DescenteTurbo"):
        arrive(ob, t_turbo + 0.2, 0.5, (0, -0.3, 0.0), T_FIN_STAND)
arrive(E["air_tuyaux"][1], t_forces - 0.2, 0.4, (-0.2, 0, 0), T_FIN_STAND)
arrive(E["intercooler"], t_ic - 0.1, 0.5, (-0.3, -0.2, 0), T_FIN_STAND)
arrive(E["air_tuyaux"][0], t_ic + 0.2, 0.4, (0, -0.2, 0), T_FIN_STAND)
arrive(E["air_tuyaux"][2], t_ic + 0.4, 0.4, (0, 0, 0.2), T_FIN_STAND)
txt_rpm = texte3d("TexteRPM", "200 000 RPM", 0.024, M["texte"], (-0.2, -0.3, Z0 + DZ + 0.03), rot=(R(90), 0, R(-57)))
pop(txt_rpm, t_rpm - 0.2, 0.3, t_fin=t_ic - 0.3)
# accessoires + caches
arrive(E["carter_distri"], t_belt - 0.4, 0.4, (0.2, 0, 0), T_FIN_STAND)
for k, (r, pu) in enumerate(E["poulies"]):
    arrive(pu, t_belt - 0.2 + 0.08 * k, 0.35, (0.2, 0, 0), T_FIN_STAND)
arrive(E["alternateur"], t_alt - 0.2, 0.45, (0.0, 0.3, 0), T_FIN_STAND)
arrive(E["clim"], t_ac - 0.4, 0.45, (0.0, 0.3, -0.1), T_FIN_STAND)
arrive(E["courroie"], t_belt + 0.15, 0.5, (0.15, 0, 0), T_FIN_STAND)
arrive(E["admission"], t_cover - 0.6, 0.45, (0, 0.25, 0), T_FIN_STAND)
arrive(E["cache_soup"], t_cover - 0.3, 0.4, (0, 0, 0.25), T_FIN_STAND)
arrive(E["cache_moteur"], t_cover + 0.05, 0.5, (0, 0, 0.3), T_FIN_STAND)
for ob in E["supports"]:
    arrive(ob, t_cover + 0.4, 0.35, (0, 0, 0.1), T_FIN_STAND)

# ------------------------------------------------------------------ vue rayons X (injection, combustion, refroidissement)
X0, X1_ = t_inject - 0.3, t_want - 0.2
for m_ in (m_bloc, m_tete, m_chem):
    a = P(m_).inputs["Alpha"]
    cle_input(a, 0, 1.0); cle_input(a, X0, 1.0); cle_input(a, X0 + 0.6, 0.12 if m_ is not m_chem else 0.2)
    cle_input(a, X1_ - 0.6, 0.12 if m_ is not m_chem else 0.2); cle_input(a, X1_, 1.0)
for m_ in (m_bloc, m_chem):
    es = P(m_).inputs["Emission Strength"]
    cle_input(es, t_heat, 0.0); cle_input(es, t_heat + 0.6, 2.5 if m_ is m_chem else 1.2); cle_input(es, t_coolant + 0.2, 2.5 if m_ is m_chem else 1.2)
    cle_input(es, t_coolant + 1.4, 0.0)
# coussinets : film d'huile (lueur doree)
cs = P(M["coussinet"]).inputs["Emission Strength"]; P(M["coussinet"]).inputs["Emission Color"].default_value = (1.0, 0.6, 0.1, 1)
cle_input(cs, 0, 0.0); cle_input(cs, t_oiled - 0.1, 0.0); cle_input(cs, t_oiled + 0.3, 3.0); cle_input(cs, t_bolt + 0.2, 0.0)
cle_input(cs, t_slip - 0.6, 0.0); cle_input(cs, t_slip - 0.2, 3.0); cle_input(cs, t_want - 0.3, 0.0)

# ------------------------------------------------------------------ cinematique : angle du vilebrequin
OM_LENT, OM_V = TAU * 0.35, TAU * 2.2
t_l0 = t_every
t_s0, t_s1 = t_air - 0.3, t_ignite + 0.35            # fenetre ralentie : compression du cylindre 1
dt = 1.0 / FPS
NF = f(DUREE)
TH = []
v = 0.0
for fr in range(1, NF + 1):
    t = (fr - 1) / FPS
    TH.append(v)
    if t < t_l0: om = 0.0
    elif t < t_boom: om = OM_LENT
    else: om = OM_LENT + (OM_V - OM_LENT) * lisse01((t - t_boom) / 1.2)
    if t >= t_car - 0.2: om = 0.0
    v += om * dt
# fenetre lente : le cylindre 1 descend au point bas a 'air', remonte au point haut pile a 'ignite'
fa, fs, fi = f(t_s0), f(t_squeezed), f(t_boom)
th_a = TH[fa - 1]
th_bas = 3 * math.pi + 2 * TAU * math.ceil((th_a - 3 * math.pi) / (2 * TAU))   # PMB avant compression du cyl 1
th_haut = th_bas + math.pi
for fr in range(fa, fi + 1):
    if fr <= fs:
        u = (fr - fa) / max(1, fs - fa); TH[fr - 1] = th_a + (th_bas - th_a) * lisse01(u)
    else:
        u = (fr - fs) / max(1, fi - fs); TH[fr - 1] = th_bas + (th_haut - th_bas) * (u ** 1.6)
for fr in range(fi + 1, NF + 1):
    t = (fr - 1) / FPS
    om = OM_LENT + (OM_V - OM_LENT) * lisse01((t - t_boom) / 1.2)
    if t >= t_car - 0.2: om = 0.0
    TH[fr - 1] = TH[fr - 2] + om * dt
TH0 = TH[fa - 1]

air = cylindre("AirComprime", (XS[0], 0, 0.2), RB - 0.001, 1.0, m_airc, 40, parent=rt); air.scale = (0, 0, 0)
ec, es_air = m_airc.node_tree.nodes["Emission"].inputs[0], m_airc.node_tree.nodes["Emission"].inputs[1]
montrer(air, X0, X1_)
for ob in E["flash"] + E["jet"]:
    montrer(ob, X0, X1_)
ZTOP = DZ + 0.0015
PAS_CH = E["chaine_L"] / 160
for fr in range(1, NF + 1):
    t = (fr - 1) / FPS
    th = TH[fr - 1]
    if t_slide + 1.0 <= t < t_car:
        poser_moteur(E, th, fr)
    elif fr == 1 or abs(t - (t_slide + 0.98)) < 0.5 / FPS:
        poser_moteur(E, 0.0, fr)
    if t_slide + 1.0 <= t < t_car:
        E["chaine"].location.x = 0.0
        E["courroie"].location.x = 0.0
    # chaine : defilement par decalage modulo le pas (effet visuel)
    rx = X0 <= t < X1_
    for i in range(4):
        a = th + PHI[i]; zp = z_piston(a)
        pp = (th - FEU[i]) % (2 * TAU)
        force = 0.0
        if rx and t >= t_boom and pp < 1.0:
            force = 1.0 - pp / 1.0
        if i == 0 and t_boom - 0.04 <= t < t_boom + 0.6:
            force = max(force, 1.35 * (1 - (t - t_boom) / 0.6))
        if t_s0 <= t < t_boom - 0.04:
            force = 0.0
        fl = E["flash"][i]
        fl.location = (XS[i], 0, max(zp + HC + 0.012, DZ - 0.02)); fl.scale = (1.1 * force, 1.1 * force, 0.6 * force + 0.001 * (force > 0))
        fl.keyframe_insert("location", frame=fr); fl.keyframe_insert("scale", frame=fr)
        E["lum"][i].energy = 12 * force; E["lum"][i].keyframe_insert("energy", frame=fr)
        sv = 0.0
        if rx and t >= t_mist - 1.3 and t < t_s0 and (pp > 2 * TAU - 0.5 or pp < 0.1):
            sv = 1.0
        if rx and t >= t_boom + 0.3 and (pp > 2 * TAU - 0.35):
            sv = 1.0
        if i == 0 and T("spray") - 0.1 <= t < t_s0:
            sv = 1.0
        if i == 0 and t_boom - 0.35 <= t < t_boom + 0.05:
            sv = lisse01((t - t_boom + 0.35) / 0.2)
        jt = E["jet"][i]; jt.scale = (sv, sv, sv); jt.keyframe_insert("scale", frame=fr)
    # air comprime du cylindre 1
    if t_air - 0.1 <= t < t_boom + 0.05:
        a = th + PHI[0]; top = z_piston(a) + HC
        air.location = (XS[0], 0, (top + ZTOP) / 2); air.scale = (1, 1, max(0.001, ZTOP - top))
        u = lisse01((t - t_squeezed) / max(0.1, t_boom - t_squeezed))
        ec.default_value = (0.3 + 0.7 * u, 0.7 - 0.45 * u, 1.0 - 0.95 * u, 1); es_air.default_value = 1.5 + 9.0 * u ** 2
    else:
        air.scale = (0, 0, 0)
    air.keyframe_insert("location", frame=fr); air.keyframe_insert("scale", frame=fr)
    ec.keyframe_insert("default_value", frame=fr); es_air.keyframe_insert("default_value", frame=fr)
    # turbo
    E["roue_compr"].rotation_euler = (t * TAU * (9 if t > t_spins else 3), 0, 0); E["roue_compr"].keyframe_insert("rotation_euler", frame=fr)
    # moteur final (accroche + fin) : tourne
    if t <= t_but + 0.1 or t >= t_key - 0.1:
        tt = t if t <= t_but + 0.1 else t - t_key
        poser_moteur(EF, tt * TAU * 3.0, fr)
        EF["roue_compr"].rotation_euler = (t * TAU * 9, 0, 0); EF["roue_compr"].keyframe_insert("rotation_euler", frame=fr)
        vib = 0.0012 if (t <= t_but + 0.1 or t >= t_key) else 0.0
        EF["root"].location = EF_POS + Vector((vib * math.sin(t * 90), vib * math.sin(t * 71), vib * math.sin(t * 77)))
        EF["root"].keyframe_insert("location", frame=fr)
for ob in (E["chaine"], E["courroie"]):
    for fc in _fcurves(ob):
        pass

# moteur final : descend dans la baie pendant 'lower'
cle(EF["root"], "location", t_lower - 0.1, EF_HAUT); cle(EF["root"], "location", t_connect - 0.1, EF_POS, "CUBIC", "EASE_IN_OUT")
cle(palan, "location", t_lower - 0.1, (0, 0, 1.25)); cle(palan, "location", t_connect - 0.1, (0, 0, 0), "CUBIC", "EASE_IN_OUT")
cle(palan, "location", t_connect + 0.3, (0, 0, 0)); cle(palan, "location", t_connect + 1.0, (0, 0, 3.0), "CUBIC", "EASE_IN")
visibilite(palan, [(t_car - 0.05, t_connect + 1.0)])
visibilite(EF["root"], [(0, t_but), (t_car - 0.05, None)])
for k, ob in enumerate(raccords):
    visibilite(ob, [(0, t_but), (t_connect + 0.1 + 0.15 * k, None)])
# capot : ouvert pendant toute la video
# phares : allumes a l'accroche et quand on tourne la cle
em = MC["led"].node_tree.nodes["Emission"].inputs[1]
cle_input(em, 0, 25.0); cle_input(em, t_but, 25.0); cle_input(em, t_but + 0.05, 0.3); cle_input(em, t_key + 0.1, 0.3); cle_input(em, t_key + 0.35, 25.0)

# ------------------------------------------------------------------ camera
W = lambda v: CAR.matrix_world @ Vector(v)
C0 = Vector((0, 0, Z0 + 0.12))
def cam_at(t):
    if t < t_but:                                                    # accroche : moteur fini dans la voiture
        a = R(-158) + 0.1 * t
        return BAIE + Vector((2.1 * math.cos(a), 2.1 * math.sin(a), 1.1)), BAIE + Vector((0, 0, -0.12)), 30
    if t < t_pb:                                                     # hologramme
        return Vector((1.1, -1.25, Z0 + 0.55)), C0 + Vector((0, 0, 0.1)), 30
    if t < t_piece:                                                  # coulee
        u = (t - t_pb) / (t_piece - t_pb)
        return Vector((1.15 - 0.15 * u, -1.35 + 0.15 * u, Z0 + 0.75)), Vector((0.1, 0, Z0 + 0.3)), 30
    if t < t_soft - 0.2:                                             # demoulage, bloc incandescent
        u = (t - t_piece) / (t_soft - t_piece)
        return Vector((0.85 - 0.1 * u, -0.95, Z0 + 0.6)), Vector((0, 0, Z0 + 0.1)), 30
    if t < t_press - 0.3:                                            # alu tendre : gros plan sur un cylindre
        u = (t - t_soft) / (t_press - t_soft)
        return Vector((XS[1] + 0.12, -0.32 + 0.04 * u, Z0 + 0.62)), Vector((XS[1], 0, Z0 + 0.18)), 32
    if t < t_next - 0.1:                                             # chemises
        return Vector((0.45, -0.62, Z0 + 0.72)), Vector((0, 0, Z0 + 0.2)), 30
    if t < t_then - 0.2:                                             # moteur retourne : vilebrequin
        u = (t - t_next) / (t_then - t_next)
        return Vector((0.62 - 0.1 * u, -0.72, Z0 + 0.55)), Vector((0, 0, Z0 + 0.0)), 30
    if t < t_slide - 0.1:                                            # piston + segments en gros plan
        u = (t - t_then) / (t_slide - t_then)
        tgt = Vector((XS[0], 0, Z0 + z_piston(0) + 0.32 + 0.0))
        return tgt + Vector((0.2 - 0.05 * u, -0.36, 0.06 - 0.05 * u)), tgt + Vector((0, 0, -0.06 - 0.04 * u)), 32
    if t < t_top - 0.1:                                              # les 4 pistons descendent
        return Vector((0.38, -0.62, Z0 + 0.72)), Vector((0, 0, Z0 + 0.26)), 30
    if t < t_sixteen - 0.3:                                          # haut ouvert, culasse
        u = (t - t_top) / (t_sixteen - t_top)
        return Vector((0.3, -0.55 + 0.05 * u, Z0 + 0.85)), Vector((0, 0, Z0 + 0.25)), 30
    if t < t_every - 0.1:                                            # soupapes + arbres a cames
        u = (t - t_sixteen) / (t_every - t_sixteen)
        return Vector((0.26 - 0.08 * u, -0.34, Z0 + 0.66)), Vector((0.0, 0, Z0 + 0.3)), 30
    if t < t_timing - 0.3:                                           # soupapes qui s'ouvrent (gros plan)
        return Vector((0.16, -0.2, Z0 + 0.52)), Vector((0.07, 0.0, Z0 + 0.3)), 32
    if t < t_fuel - 0.2:                                             # chaine de distribution (face avant)
        u = (t - t_timing) / (t_fuel - t_timing)
        return Vector((0.78, -0.3 + 0.08 * u, Z0 + 0.35)), Vector((XF, 0, Z0 + 0.14)), 30
    if t < t_inject - 0.2:                                           # injecteurs + rail
        u = (t - t_fuel) / (t_inject - t_fuel)
        return Vector((0.2 + 0.1 * u, 0.6, Z0 + 0.65)), Vector((0.0, 0.08, Z0 + 0.36)), 30
    if t < t_boom + 0.7:                                             # rayons X : cylindre 1 (injection, compression, Boom)
        return Vector((XS[0] + 0.16, -0.44, Z0 + 0.3)), Vector((XS[0] + 0.05, 0, Z0 + 0.2)), 32
    if t < t_want - 0.2:                                             # chaleur, eau, huile (rayons X)
        u = (t - t_boom) / (t_want - t_boom)
        return Vector((0.38 + 0.08 * u, -0.72, Z0 + 0.35)), Vector((0, 0, Z0 + 0.1)), 30
    if t < t_spins - 0.2:                                            # turbo arrive (cote echappement)
        return Vector((0.35, -1.0, Z0 + 0.5)), Vector((0, -0.15, Z0 + 0.18)), 30
    if t < t_forces - 0.2:                                           # roue du compresseur (gros plan)
        tb = Vector((-0.105, -0.22, Z0 + DZ - 0.04))
        return tb + Vector((-0.2, -0.13, 0.08)), tb + Vector((0, 0, 0)), 34
    if t < t_belt - 0.3:                                             # air force + intercooler
        u = (t - t_forces) / (t_belt - t_forces)
        return Vector((-0.6 + 0.1 * u, -1.05, Z0 + 0.55)), Vector((-0.15, -0.2, Z0 + 0.15)), 30
    if t < t_cover - 0.5:                                            # courroie + accessoires (face avant)
        u = (t - t_belt) / (t_cover - t_belt)
        return Vector((0.85, 0.28 - 0.12 * u, Z0 + 0.3)), Vector((XF, 0.04, Z0 + 0.07)), 30
    if t < t_car:                                                    # cache moteur
        u = (t - t_cover) / (t_car - t_cover)
        return Vector((0.75 - 0.1 * u, -0.85, Z0 + 0.85)), Vector((0, 0, Z0 + 0.22)), 30
    if t < t_bravo - 0.2:                                            # le moteur descend dans la voiture
        u = (t - t_car) / (t_bravo - t_car)
        p = W((-2.7, -1.6, 1.7)); v = W((-1.36, 0.0, 0.95 + 0.4 * (1 - u)))
        return p, v, 30
    u = (t - t_bravo) / (DUREE - t_bravo)                            # felicitations : on recule autour de la voiture
    a = R(-152) + R(32) * lisse01(u)
    rr = 2.6 + 2.0 * u
    return BAIE + Vector((rr * math.cos(a + math.pi * 0.0), rr * math.sin(a), 1.0 + 0.3 * u)), BAIE + Vector((0.4 * u, 0.4 * u, -0.25 * u)), 28

rendu(s, samples=12)
for fr in range(1, NF + 1):
    t = (fr - 1) / FPS
    p, vv, lens = cam_at(t)
    cam.location = p; cam.keyframe_insert("location", frame=fr)
    cvise.location = vv; cvise.keyframe_insert("location", frame=fr)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=fr)
for ob in (cam, cvise):
    constant(ob, "location")
cam.data.clip_start = 0.01
s.render.use_motion_blur = False
lancer(s, os.path.join(ICI, "images"))

"""Video 'How do you build a boat' : du tronc flottant au navire en acier, dans un port de ville.
python scene_bateau.py [--test 1,5,9] [--range 1:1080] [--out DOSSIER]"""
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
s = init(DUREE, graine=11)
REAL = os.environ.get("REALISTE") == "1"
if REAL:
    import realiste
    realiste.REMPLACE["Planche"] = lambda m: realiste._pbr(m, "brown_planks_05", 1.5, relief=0.4)
    realiste.REMPLACE["BoisCreux"] = lambda m: realiste._pbr(m, "brown_planks_08", 1.0, (1.0, 0.8, 0.6), 0.3, relief=0.3)
    realiste.REMPLACE["Quai"] = lambda m: realiste._pbr(m, "castle_brick_07", 3.0, relief=0.5)
    realiste.REMPLACE["Pont"] = lambda m: realiste._pbr(m, "brown_planks_03", 1.2, relief=0.3)

# ------------------------------------------------------------------ temps cles
t_pb = T("problem"); t_tronc = T("hold"); t_flotte = T("floats"); t_roule = T("rolling")
t_lie = T("tie"); t_radeau = T("raft"); t_tremp = T("soaked")
t_idee = T("Then"); t_creuse = T("hollow"); t_canoe = T("canoe"); t_assis = T("sit")
t_pagaie = T("paddling"); t_epuise = T("exhausting"); t_mat = T("mast"); t_voile = T("sail")
t_vent = T("wind"); t_dirige = T("steer"); t_gouv = T("rudder")
t_loin = T("far"); t_vagues = T("fills"); t_coque = T("bigger"); t_planche = T("plank")
t_pourrit = T("rots"); t_fuit = T("leaks"); t_acier = T("steel"); t_rivet = T("riveted")
t_moteur = T("engine"); t_helice = T("propeller"); t_cabine = T("cabin"); t_pont = T("deck", 1)
t_nuit = T("lights"); t_bravo = T("Congratulations")

# ------------------------------------------------------------------ materiaux
M = dict(
    eau=mat_eau("Eau", (0.0, 0.42, 0.75), 0.2), quai=mat("Quai", (0.55, 0.5, 0.45), 0.85),
    tronc=mat("Tronc", (0.35, 0.18, 0.06), 0.9), creux=mat("BoisCreux", (0.7, 0.5, 0.3), 0.7),
    planche=mat("Planche", (0.5, 0.3, 0.14), 0.7, bruit=0.4, echelle=18), pont=mat("Pont", (0.6, 0.42, 0.25), 0.6),
    corde=mat("Corde", (0.75, 0.62, 0.38), 0.9), voile=mat("Voile", (0.95, 0.93, 0.86), 0.8),
    acier=mat("AcierCoque", (0.10, 0.12, 0.14), 0.35, metal=0.7), rouge=mat("Rouge", (0.7, 0.05, 0.04), 0.4),
    blanc=mat("Blanc", (0.92, 0.92, 0.9), 0.4), fonte=mat("Fonte", (0.05, 0.05, 0.055), 0.45, metal=0.7),
    laiton=mat("Laiton", (0.85, 0.6, 0.22), 0.25, metal=1.0), pourri=mat("Pourri", (0.08, 0.06, 0.03), 0.95),
    ecume=mat("Ecume", (0.9, 0.95, 1.0), 0.2), goutte=mat("Goutte", (0.4, 0.7, 1.0), 0.05),
    jet=mat("Jet", (0.55, 0.8, 1.0), 0.05, alpha=0.7), fumee=mat("Fumee", (0.35, 0.35, 0.37), 1.0),
    vent=mat_emission("Vent", (0.9, 0.95, 1.0), 1.5), etincelle=mat_emission("Etincelle", (1.0, 0.55, 0.1), 25.0),
    fantome=mat_emission("Fantome", (0.1, 0.75, 1.0), 4.0), cale=mat("Cale", (0.3, 0.2, 0.1), 0.9),
)
hublot = mat_emission("Hublot", (1.0, 0.8, 0.45), 0.0)
fanal = mat_emission("Fanal", (1.0, 0.9, 0.6), 0.0)

ciel_vif(1.0, nuages=False)
sol = soleil(4.5, (50, -10, 30))
cam, cvise = camera(30)

# ------------------------------------------------------------------ decor : un port (canal) en ville
import ville
if REAL:
    ville.textures_reelles()
D_CANAL = 18.0
NIV = -0.9                      # niveau de l'eau
MV, Y_FAC = ville.rue(x0=-60, x1=160, demi_chaussee=D_CANAL, larg_trottoir=8.0)
bpy.data.objects.remove(bpy.data.objects["Chaussee"])
boite("Eau", -150, 400, -D_CANAL, D_CANAL, -6, NIV, M["eau"])
for c in (-1, 1):
    ya, yb = sorted((c * D_CANAL, c * (D_CANAL + 8)))
    boite("MurQuai", -150, 400, ya, yb, -6, -0.3, M["quai"])
if REAL:
    ville.mobilier(Y_FAC, x0=-50, x1=150, demi_chaussee=D_CANAL)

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
def solidifie(ob, e=0.04):
    md = ob.modifiers.new("ep", "SOLIDIFY"); md.thickness = e; md.offset = 1.0
    return lisse(ob)

def coque(nom, L, B, D, bandes, m, parent, decoupe=1, nu=48, nv_bande=3, tonture=0.25):
    """Coque de bateau (pointe a l'avant +x). Retourne la liste [bande][morceau] d'objets.
    Gunwale (plat-bord) a z = 0 (+ tonture), quille a z = -D."""
    def larg(x):
        u = 2 * x / L
        if u >= 0:
            return B / 2 * max(0.0, 1 - u ** 2) ** 0.55
        return B / 2 * max(0.0, 1 - abs(u) ** 5) ** 0.5
    def pt(u, v, cote):
        x = -L / 2 + L * u
        w = larg(x); uu = abs(2 * x / L)
        zb = -D * (1 - 0.55 * uu ** 4)
        zt = tonture * uu ** 2
        y = cote * w * math.sin(v * math.pi / 2) ** 0.55
        z = zb + (zt - zb) * v ** 0.85
        return (x, y, z)
    res = []
    nv = bandes * nv_bande
    for b in range(bandes):
        ligne = []
        for p in range(decoupe):
            me = bpy.data.meshes.new(nom); bm = bmesh.new()
            u0, u1 = p / decoupe, (p + 1) / decoupe
            iu = [u0 + (u1 - u0) * i / (nu // decoupe) for i in range(nu // decoupe + 1)]
            iv = [(b * nv_bande + j) / nv for j in range(nv_bande + 1)]
            for cote in (-1, 1):
                g = [[bm.verts.new(pt(u, v, cote)) for v in iv] for u in iu]
                for i in range(len(iu) - 1):
                    for j in range(len(iv) - 1):
                        q = [g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]]
                        bm.faces.new(q if cote > 0 else q[::-1])
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            bm.to_mesh(me); bm.free()
            o = nouveau(f"{nom}_{b}_{p}", me, m, parent)
            solidifie(o, 0.05)
            ligne.append(o)
        res.append(ligne)
    return res, larg

def eclabousse(t0, centre, n=14, r=1.0, h=1.2, taille=0.06, m=None):
    for _ in range(n):
        e = sphere("Eclab", (0, 0, 0), taille * random.uniform(0.6, 1.4), m or M["ecume"], 2)
        a = random.uniform(0, 2 * math.pi); rr = random.uniform(0.3, 1) * r
        c = Vector(centre)
        cle(e, "location", t0, tuple(c))
        cle(e, "location", t0 + 0.25, tuple(c + Vector((rr * math.cos(a) * 0.6, rr * math.sin(a) * 0.6, h * random.uniform(0.6, 1)))))
        cle(e, "location", t0 + 0.6, tuple(c + Vector((rr * math.cos(a), rr * math.sin(a), -0.2))))
        cle(e, "scale", 0, (0, 0, 0)); cle(e, "scale", t0 - 0.01, (0, 0, 0)); cle(e, "scale", t0 + 0.05, (1, 1, 1))
        cle(e, "scale", t0 + 0.55, (0.6, 0.6, 0.6)); cle(e, "scale", t0 + 0.62, (0, 0, 0))

# ------------------------------------------------------------------ personnage
import humain as HU
inv = HU.charger("Inventeur"); perso = inv.racine
Y_A = -9.0                     # couloir d'action sur l'eau

# 1. le tronc
log = vide("Tronc", (0, Y_A, NIV + 0.05))
cylindre("Bille", (0, 0, 0), 0.32, 3.2, M["tronc"], 20, axe="X", parent=log)
visible(log, t_tronc - 0.3, t_lie)
# 2. le radeau (5 billes + cordes)
radeau = vide("Radeau", (0, Y_A, NIV + 0.05))
billes = []
for k, y in enumerate((-1.2, -0.6, 0.0, 0.6, 1.2)):
    b = cylindre("BilleR", (0, y, 0), 0.3, 3.6 + 0.2 * (k % 2), M["tronc"], 20, axe="X", parent=radeau)
    billes.append(b)
cordes = [cylindre("Lien", (x, 0, 0), 0.34, 3.0, M["corde"], 16, axe="Y", parent=radeau) for x in (-1.2, 1.2)]
for o in cordes:
    o.scale = (0.12, 1, 1)
# 3. le grand tronc puis la pirogue
X_C0 = 0.0
grand = vide("GrandTronc", (X_C0, Y_A + 3.2, NIV + 0.15))
cylindre("Grume", (0, 0, 0), 0.5, 4.6, M["tronc"], 24, axe="X", parent=grand)
cano = vide("Canoe", (X_C0, Y_A + 3.2, NIV + 0.32))
cpieces, _ = coque("Pirogue", 4.6, 0.95, 0.55, 1, M["tronc"], cano, tonture=0.12)
cint = cylindre("Fond", (0, 0, -0.38), 0.3, 3.0, M["creux"], 16, axe="X", parent=cano); cint.scale = (1, 1, 0.25)
pagaie = vide("Pagaie", (0.2, 0, 0.35), cano)
cylindre("Manche", (0, 0, 0), 0.025, 1.6, M["planche"], 8, axe="Z", parent=pagaie)
pal = boite("Pale", -0.08, 0.08, -0.015, 0.015, -1.15, -0.7, M["planche"], parent=pagaie)
mat_ = vide("Mat", (0.6, 0, 0), cano)
cylindre("Mat", (0, 0, 1.6), 0.045, 3.2, M["planche"], 10, parent=mat_)
cylindre("Bome", (-0.85, 0, 0.55), 0.03, 1.8, M["planche"], 8, axe="X", parent=mat_)
me = bpy.data.meshes.new("Voile"); bm = bmesh.new()
pts_v = []
NS = 8
for i in range(NS + 1):
    for j in range(NS + 1 - i):
        pass
vg = [[None] * (NS + 1) for _ in range(NS + 1)]
for i in range(NS + 1):          # i : hauteur, j : profondeur (le long de la bome)
    for j in range(NS + 1):
        z = 0.6 + 2.5 * i / NS
        lx = -1.7 * (j / NS) * (1 - i / NS)
        creux = 0.25 * math.sin(math.pi * j / NS) * (1 - i / NS)
        vg[i][j] = bm.verts.new((lx, creux, z))
for i in range(NS):
    for j in range(NS):
        bm.faces.new([vg[i][j], vg[i][j + 1], vg[i + 1][j + 1], vg[i + 1][j]])
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bm.to_mesh(me); bm.free()
voile = solidifie(nouveau("Voile", me, M["voile"], mat_), 0.01)
gouv = vide("Gouvernail", (-2.25, 0, -0.05), cano)
boite("Safran", -0.45, 0.0, -0.025, 0.025, -0.5, 0.05, M["planche"], parent=gouv)
cylindre("Barre", (0.35, 0, 0.12), 0.02, 0.8, M["planche"], 8, axe="X", parent=gouv)
eau_in = boite("EauDedans", -1.6, 1.6, -0.32, 0.32, -0.45, -0.44, M["eau"], parent=cano)

# 4. le navire (construit sur le quai, lance de cote)
X_S, Y_S = 62.0, -22.0
Z_CALE = 0.15 + 0.9
L_S, B_S, D_S = 10.0, 3.4, 2.4
nav = vide("Navire", (X_S, Y_S, Z_CALE + D_S))
for x in (-3, -1, 1, 3):
    boite("Cale", X_S + x - 0.3, X_S + x + 0.3, Y_S - 1.0, Y_S + 1.0, 0.15, Z_CALE + 0.05, M["planche"])
bois, larg_s = coque("Bordage", L_S, B_S, D_S, 6, M["planche"], nav)
toles, _ = coque("Tole", L_S * 1.004, B_S * 1.012, D_S * 1.004, 6, M["acier"], nav, decoupe=3)
for i, ligne in enumerate(toles):
    for o in ligne:
        if i >= 4:
        if i < 2:
            o.data.materials[0] = M["rouge"]
couples = barres("Couples", [((x, -larg_s(x), 0.15 * (2 * x / L_S) ** 2), (x, larg_s(x), 0.15 * (2 * x / L_S) ** 2)) for x in [-4 + k for k in range(9)]],
                 0.05, M["planche"], parent=nav)
pont_ob = None
me = bpy.data.meshes.new("PontNavire"); bm = bmesh.new()
xs = [-L_S / 2 + L_S * i / 40 for i in range(41)]
gauche = [bm.verts.new((x, -larg_s(x) * 0.985, 0.25 * (2 * x / L_S) ** 2 + 0.02)) for x in xs]
droite = [bm.verts.new((x, larg_s(x) * 0.985, 0.25 * (2 * x / L_S) ** 2 + 0.02)) for x in xs]
for i in range(40):
    bm.faces.new([gauche[i], gauche[i + 1], droite[i + 1], droite[i]])
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bm.to_mesh(me); bm.free()
pont_ob = solidifie(nouveau("PontNavire", me, M["pont"], nav), 0.06)
moteur = vide("Moteur", (-1.5, 0, -1.6), nav)
boite("Bloc", -1.0, 1.0, -0.6, 0.6, 0, 1.0, M["fonte"], parent=moteur)
for k in range(4):
    cylindre("Cylindre", (-0.6 + 0.4 * k, 0, 1.2), 0.15, 0.4, M["laiton"], 16, parent=moteur)
cylindre("Arbre", (-2.3, 0, 0.35), 0.06, 2.6, M["acier"], 12, axe="X", parent=moteur)
helice = vide("Helice", (-L_S / 2 + 0.15, 0, -1.35), nav)
for k in range(3):
    pl = boite("PaleH", -0.04, 0.04, -0.06, 0.06, 0.05, 0.55, M["laiton"], parent=helice)
    pl.rotation_euler = (R(120 * k), R(20), 0)
cylindre("Moyeu", (0, 0, 0), 0.1, 0.2, M["laiton"], 16, axe="X", parent=helice)
cabine = vide("Cabine", (-0.8, 0, 0.0), nav)
boite("Roof", -1.6, 1.6, -1.0, 1.0, 0.05, 2.1, M["blanc"], parent=cabine)
boite("ToitCab", -1.75, 1.75, -1.12, 1.12, 2.1, 2.22, M["pont"], parent=cabine)
for x in (-1.0, -0.1, 0.8):
    for c in (-1, 1):
        cylindre("Hublot", (x, c * 1.0, 1.45), 0.18, 0.06, hublot, 20, axe="Y", parent=cabine)
cylindre("Hublot", (1.6, 0, 1.45), 0.2, 0.06, hublot, 20, axe="X", parent=cabine)
chem = vide("Cheminee", (-0.6, 0, 2.2), nav)
cylindre("Fut", (0, 0, 0.8), 0.32, 1.6, M["noir"] if "noir" in M else M["fonte"], 20, parent=chem)
cylindre("Bandeau", (0, 0, 1.3), 0.335, 0.3, M["rouge"], 20, parent=chem)
mat_n = cylindre("MatNav", (2.6, 0, 1.6), 0.05, 3.2, M["blanc"], 10, parent=nav)
lampe = sphere("Fanal", (2.6, 0, 3.25), 0.12, fanal, 2, parent=nav)
lum_cab = bpy.data.lights.new("LumCab", "POINT"); lum_cab.energy = 0; lum_cab.color = (1, 0.75, 0.45)
lc = bpy.data.objects.new("LumCab", lum_cab); col().objects.link(lc); lc.parent = nav; lc.location = (-0.8, -1.6, 1.6)
pourri = []
for k in range(10):
    b, p = random.randint(0, 4), random.uniform(-3.5, 3.5)
    u = (p + L_S / 2) / L_S
    zb = -D_S * (1 - 0.55 * abs(2 * p / L_S) ** 4); z = zb + (0 - zb) * ((b + 0.5) / 6) ** 0.85
    y = -larg_s(p) * math.sin(((b + 0.5) / 6) * math.pi / 2) ** 0.55 - 0.06
    o = sphere("Pourri", (p, y, z), random.uniform(0.18, 0.35), M["pourri"], 2, parent=nav); o.scale = (1, 0.15, 0.7)
    pourri.append(o)

# ------------------------------------------------------------------ fantome du resultat (accroche)
bpy.context.view_layer.update()
fant_root = vide("FantomeRacine", (0, Y_A + 1.5, NIV + 2.0))
src = [o for l in toles for o in l] + [pont_ob] + [o for o in cabine.children] + [o for o in chem.children] + [mat_n]
for o in src:
    if o.type != "MESH":
        continue
    g = o.copy(); g.data = o.data.copy(); g.data.materials.clear(); g.data.materials.append(M["fantome"])
    col().objects.link(g); g.parent = None
    g.matrix_world = Matrix_ = (nav.matrix_world.inverted() @ o.matrix_world)
    g.parent = fant_root
    for md in list(g.modifiers):
        g.modifiers.remove(md)
    w = g.modifiers.new("fil", "WIREFRAME"); w.thickness = 0.03
    g.animation_data_clear()
cle(fant_root, "rotation_euler", 0, (0, 0, R(-25)))
cle(fant_root, "rotation_euler", t_pb, (0, 0, R(30)))
cle(fant_root, "scale", 0, (1, 1, 1)); cle(fant_root, "scale", t_pb - 0.35, (1, 1, 1))
cle(fant_root, "scale", t_pb + 0.05, (0, 0, 0), "BACK", "EASE_IN")
visible(fant_root, 0, t_pb + 0.1)

# ------------------------------------------------------------------ animation
# tronc qui roule
cle(log, "rotation_euler", 0, (0, 0, 0)); cle(log, "rotation_euler", t_roule - 0.2, (0, 0, 0))
cle(log, "rotation_euler", t_roule + 0.9, (R(360), 0, 0), "QUAD", "EASE_IN_OUT")
eclabousse(t_roule + 0.2, (0, Y_A - 0.4, NIV), 18, 1.2, 1.0)
eclabousse(t_roule + 0.6, (0.6, Y_A - 0.2, NIV), 14, 1.0, 0.8)
# radeau : billes une par une, puis cordes
visible(radeau, t_lie - 0.05, t_assis + 0.3)
for k, b in enumerate(billes):
    apparait(b, t_lie + 0.15 * k, 0.3)
for k, o in enumerate(cordes):
    apparait(o, T("together") + 0.15 * k, 0.3)
# raft bouge sur les vagues
for k in range(int((t_assis - t_lie) * 2) + 1):
    t = t_lie + k * 0.5
    cle(radeau, "rotation_euler", t, (R(2.5 * math.sin(k * 1.3)), R(1.5 * math.cos(k * 0.9)), 0))
for k in range(3):        # vagues qui passent par-dessus
    eclabousse(t_tremp - 0.4 + 0.3 * k, (random.uniform(-1, 1), Y_A - 1.6, NIV + 0.1), 20, 1.4, 1.3, 0.07)
# grand tronc -> pirogue
visible(grand, t_creuse - 0.4, t_canoe)
apparait(grand, t_creuse - 0.4, 0.35)
for k in range(24):       # copeaux
    t0 = t_creuse + 0.05 * k
    e = boite("Copeau", -0.05, 0.05, -0.02, 0.02, -0.01, 0.01, M["creux"])
    x0 = random.uniform(-1.8, 1.8)
    cle(e, "location", t0, (X_C0 + x0, Y_A + 3.2, NIV + 0.6))
    cle(e, "location", t0 + 0.5, (X_C0 + x0 + random.uniform(-0.6, 0.6), Y_A + 3.2 + random.uniform(-1, 1), NIV + 1.4))
    cle(e, "location", t0 + 0.9, (X_C0 + x0 + random.uniform(-1, 1), Y_A + 3.2 + random.uniform(-1.5, 1.5), NIV - 0.1))
    cle(e, "rotation_euler", t0, (0, 0, 0)); cle(e, "rotation_euler", t0 + 0.9, (random.uniform(0, 9), random.uniform(0, 9), 0))
    cle(e, "scale", 0, (0, 0, 0)); cle(e, "scale", t0 - 0.01, (0, 0, 0)); cle(e, "scale", t0 + 0.02, (1, 1, 1))
    cle(e, "scale", t0 + 0.85, (1, 1, 1)); cle(e, "scale", t0 + 0.9, (0, 0, 0))
visible(cano, t_canoe - 0.05, t_coque - 0.2)
visible(pagaie, t_canoe, t_mat - 0.1)
visible(mat_, t_mat - 0.15)
cle(mat_, "scale", 0, (1, 1, 0)); cle(mat_, "scale", t_mat - 0.15, (1, 1, 0))
cle(mat_, "scale", t_mat + 0.3, (1, 1, 1), "BACK", "EASE_OUT")
cle(voile, "scale", 0, (0, 0, 0)); cle(voile, "scale", t_voile - 0.15, (0, 0, 0))
cle(voile, "scale", t_voile + 0.3, (1, 0.3, 1), "BACK", "EASE_OUT")
cle(voile, "scale", t_vent - 0.05, (1, 0.3, 1)); cle(voile, "scale", t_vent + 0.25, (1, 1.6, 1), "BACK", "EASE_OUT")
apparait(gouv, t_gouv - 0.1, 0.35)
visible(eau_in, t_vagues)
cle(eau_in, "location", t_vagues, (0, 0, 0)); cle(eau_in, "location", t_coque - 0.3, (0, 0, 0.3))
# trainees de vent
for k in range(10):
    y0 = random.uniform(-1.5, 2.5); z0 = random.uniform(0.6, 2.6); t0 = t_vent - 0.2 + 0.12 * k
    vt = courbe("Vent", [(0, y0, z0), (1.2, y0 + 0.1, z0 + 0.15), (2.4, y0, z0)], 0.012, M["vent"])
    vt.parent = None
    cle(vt, "scale", 0, (0, 0, 0)); cle(vt, "scale", t0 - 0.01, (0, 0, 0)); cle(vt, "scale", t0 + 0.1, (1, 1, 1))
    cle(vt, "scale", t0 + 0.55, (1, 1, 1)); cle(vt, "scale", t0 + 0.6, (0, 0, 0))
    vt["t0"] = t0
VENTS = [o for o in bpy.data.objects if o.name.startswith("Vent")]

def x_canoe(t):
    """Position x de la pirogue (avant +x)."""
    if t < t_pagaie:
        return X_C0
    x = X_C0
    seg = [(t_pagaie, t_vent, 0.7), (t_vent, t_gouv + 0.3, 2.2), (t_gouv + 0.3, t_coque, 3.2)]
    for a, b, v in seg:
        if t > a:
            x += (min(t, b) - a) * v
    return x
def lacet(t):
    if t_dirige - 0.7 <= t <= t_gouv + 0.2:
        u = (t - t_dirige + 0.7)
        return R(28) * math.sin(u * 4.5) * min(1.0, u)
    return 0.0
for o in VENTS:
    t0 = o["t0"]
    cle(o, "location", t0, (x_canoe(t0) - 4.0, Y_A + 3.2, NIV)); cle(o, "location", t0 + 0.6, (x_canoe(t0 + 0.6) - 0.5, Y_A + 3.2, NIV))
for k in range(3):        # vagues dans la pirogue
    t0 = t_vagues - 0.4 + 0.35 * k
    eclabousse(t0, (x_canoe(t0) + random.uniform(-1, 1), Y_A + 3.2 - 0.6, NIV + 0.2), 22, 1.0, 1.1, 0.035)

# navire : couples, bordages, pourriture, toles rivetees, moteur, helice, pont, cabine
visible(nav, t_coque - 0.2)
apparait(couples, t_coque - 0.2, 0.4)
N_B = len(bois)
for k, ligne in enumerate(bois):
    for o in ligne:
        apparait(o, t_planche - 0.2 + (t_pourrit - 0.4 - t_planche) * k / (N_B - 1), 0.3)
for k, o in enumerate(pourri):
    apparait(o, t_pourrit + 0.06 * k, 0.4)
jets = []
for k in range(6):
    p = random.uniform(-3.5, 3.0); z = random.uniform(-1.9, -0.8)
    j = cylindre("JetFuite", (0, 0, 0), 0.03, 0.9, M["jet"], 8, axe="Y", parent=nav)
    j.location = (p, -larg_s(p) * 0.95 - 0.45, z)
    j.rotation_euler = (R(-20), 0, 0)
    cle(j, "scale", 0, (0, 0, 0)); cle(j, "scale", t_fuit - 0.1 + 0.08 * k, (0, 0, 0))
    cle(j, "scale", t_fuit + 0.1 + 0.08 * k, (1, 1, 1)); cle(j, "scale", t_acier - 0.2, (1, 1, 1)); cle(j, "scale", t_acier, (0, 0, 0))
plaques = [o for ligne in toles for o in ligne]
t_a, t_b = t_acier - 0.1, t_moteur - 0.3
for k, o in enumerate(plaques):
    t0 = t_a + (t_b - t_a) * k / (len(plaques) - 1)
    apparait(o, t0, 0.22)
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    ctr = sum(bb, Vector()) / 8
    lc_ = nav.matrix_world.inverted() @ ctr
    for j in range(4):
        e = sphere("Etincelle", (0, 0, 0), 0.03, M["etincelle"], 1, parent=nav)
        ts = t0 + 0.1
        cle(e, "location", ts, tuple(lc_ + Vector((0, -0.25 if lc_.y < 0 else 0.25, 0))))
        cle(e, "location", ts + 0.4, tuple(lc_ + Vector((random.uniform(-0.6, 0.6), (-1 if lc_.y < 0 else 1) * random.uniform(0.5, 1.2), random.uniform(-0.6, 0.4)))))
        cle(e, "scale", 0, (0, 0, 0)); cle(e, "scale", ts - 0.01, (0, 0, 0)); cle(e, "scale", ts + 0.03, (1, 1, 1))
        cle(e, "scale", ts + 0.38, (0.3, 0.3, 0.3)); cle(e, "scale", ts + 0.42, (0, 0, 0))
for ligne in bois:
    for o in ligne:
        disparait(o, t_b + 0.1, 0.05)
for o in pourri:
    disparait(o, t_a, 0.2)
disparait(couples, t_b + 0.1, 0.05)
apparait(moteur, t_moteur - 0.1, 0.35)
apparait(helice, t_helice - 0.1, 0.3)
cle(helice, "rotation_euler", t_helice + 0.2, (0, 0, 0))
cle(helice, "rotation_euler", DUREE, (R(360 * 3 * (DUREE - t_helice)), 0, 0))
for fc in _fcurves(helice):
    if fc.data_path == "rotation_euler":
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
apparait(pont_ob, t_pont - 0.15, 0.3)
apparait(cabine, t_cabine - 0.1, 0.35)
apparait(chem, t_cabine + 0.15, 0.3)
apparait(mat_n, t_pont + 0.1, 0.3)
apparait(lampe, t_pont + 0.15, 0.2)
# fumee de la cheminee
for k in range(16):
    t0 = t_cabine + 0.4 + 0.3 * k
    p = sphere("Fumee", (0, 0, 0), 0.25, M["fumee"], 2, parent=nav)
    cle(p, "location", t0, (-0.6, 0, 3.9)); cle(p, "location", t0 + 1.6, (-2.4, 0.3, 5.6))
    cle(p, "scale", 0, (0, 0, 0)); cle(p, "scale", t0 - 0.01, (0, 0, 0)); cle(p, "scale", t0 + 0.4, (1, 1, 1))
    cle(p, "scale", t0 + 1.6, (2.2, 2.2, 2.2)); cle(p, "scale", t0 + 1.7, (0, 0, 0))
# lancement de cote puis depart
t_l0, t_l1 = t_bravo - 0.55, t_bravo + 0.35
cle(nav, "location", t_l0, (X_S, Y_S, Z_CALE + D_S))
cle(nav, "location", t_l0 + 0.45, (X_S, Y_S + 4.4, Z_CALE + D_S - 0.6), "QUAD", "EASE_IN")
cle(nav, "location", t_l1, (X_S, Y_S + 8.5, NIV + 1.25), "QUAD", "EASE_OUT")
cle(nav, "location", DUREE, (X_S + 6.5, Y_S + 9.0, NIV + 1.25))
cle(nav, "rotation_euler", t_l0, (0, 0, 0)); cle(nav, "rotation_euler", t_l0 + 0.45, (R(14), 0, 0))
cle(nav, "rotation_euler", t_l1, (R(-6), 0, 0)); cle(nav, "rotation_euler", t_l1 + 0.6, (R(3), 0, 0))
cle(nav, "rotation_euler", t_l1 + 1.3, (0, 0, 0))
eclabousse(t_l1 - 0.15, (X_S + 2, -14.6, NIV), 30, 3.0, 2.4, 0.12)
eclabousse(t_l1 - 0.05, (X_S - 2.5, -14.6, NIV), 30, 3.0, 2.0, 0.12)

# nuit : lumieres
bg = bpy.context.scene.world.node_tree.nodes["Background"].inputs[1]
sun = sol.data; base_bg = bg.default_value; base_sun = sun.energy
def cle_lum(t, fb, fs):
    bg.default_value = base_bg * fb; bg.keyframe_insert("default_value", frame=f(t))
    sun.energy = base_sun * fs; sun.keyframe_insert("energy", frame=f(t))
cle_lum(0, 1, 1); cle_lum(t_nuit - 0.15, 1, 1); cle_lum(t_nuit + 0.35, 0.08, 0.02)
for m_, v in ((hublot, 18.0), (fanal, 40.0)):
    n_ = m_.node_tree.nodes["Emission"].inputs[1]
    n_.default_value = 0; n_.keyframe_insert("default_value", frame=f(t_nuit))
    n_.default_value = v; n_.keyframe_insert("default_value", frame=f(t_nuit + 0.3))
lum_cab.keyframe_insert("energy", frame=f(t_nuit)); lum_cab.energy = 300; lum_cab.keyframe_insert("energy", frame=f(t_nuit + 0.3))
nv = MV["vitre_nuit"].node_tree.nodes["Emission"].inputs[1]
nv.default_value = 0; nv.keyframe_insert("default_value", frame=f(t_nuit))
nv.default_value = 4; nv.keyframe_insert("default_value", frame=f(t_nuit + 0.3))

# ------------------------------------------------------------------ cles image par image
def cam_at(t):
    if t < t_pb:
        a = R(-70) + 0.16 * t
        c = Vector((0, Y_A + 1.5, NIV + 2.0))
        return (c.x + 14 * math.cos(a), c.y + 14 * math.sin(a), c.z + 3.0), tuple(c), 30
    if t < t_tronc - 0.2:
        return (1.8, -24.5, 2.0), (0, -12, 0.0), 28
    if t < t_lie - 0.2:
        return (3.8, Y_A - 4.5, NIV + 0.75), (0, Y_A, NIV + 0.1), 30
    if t < t_creuse - 0.4:
        return (5.2, Y_A - 6.5, NIV + 1.9), (0, Y_A, NIV + 0.4), 30
    if t < t_canoe - 0.1:
        return (5.0, Y_A - 5.5, NIV + 1.8), (0, Y_A + 2.6, NIV + 0.3), 30
    x = x_canoe(t)
    if t < t_mat - 0.4:
        return (x + 3.3, Y_A - 2.8, NIV + 1.0), (x, Y_A + 3.2, NIV + 0.6), 30
    if t < t_vagues - 0.6:
        return (x + 7.5, Y_A - 5.5, NIV + 2.2), (x, Y_A + 3.2, NIV + 1.4), 30
    if t < t_coque - 0.2:
        return (x + 2.6, Y_A - 0.2, NIV + 1.3), (x, Y_A + 3.2, NIV + 0.1), 28
    if t < t_acier - 0.15:
        return (X_S + 8.5, -9.0, 3.0), (X_S, Y_S, 2.2), 30
    if t < t_moteur - 0.25:
        return (X_S + 9.0, -10.0, 3.5), (X_S, Y_S, 2.2), 30
    if t < t_helice - 0.15:
        return (X_S + 3.5, -15.5, 8.5), (X_S - 1.5, Y_S, 2.2), 30
    if t < t_cabine - 0.2:
        return (X_S - 8.5, -13.0, 1.6), (X_S - 4.8, Y_S, 1.5), 32
    if t < t_l0:
        return (X_S + 7.5, -11.0, 7.0), (X_S, Y_S, 3.8), 30
    u = min(1.0, (t - t_l0) / (DUREE - t_l0))
    return (X_S + 14 + 4 * u, -1.5, 2.5), (X_S + 2 * u, -14.0, 1.4), 30

# personnage : positions et poses
def perso_at(t):
    if t < t_tronc - 0.2:
        return (0, -18.6, 0.15), R(90), HU.POSES["admire"], True
    if t < t_lie - 0.1:
        z = NIV - 1.15
        if t_roule - 0.2 <= t <= t_roule + 0.9:
            z -= 0.9 * math.sin(math.pi * (t - t_roule + 0.2) / 1.1)
        return (0, Y_A - 0.55, z), R(90), HU.POSES["pousse"], False
    if t < t_assis:
        dx = 0.015 * math.sin(t * 60) if t_tremp <= t <= t_tremp + 0.8 else 0.0
        return (dx, Y_A, NIV + 0.33), R(90) if t < t_creuse else R(60), HU.POSES["admire"] if t < t_tremp else HU.POSES["debout"], True
    if t < t_coque - 0.2:
        return None, 0, HU.POSES["assis"], False
    return (X_S + 6.2, -19.4, 0.15), R(165), HU.POSES["admire"], True

assis_pos = Vector((-0.6, 0.0, -0.35))
inv.poser(HU.POSES["assis"]); bpy.context.view_layer.update()
_h = inv.arm.matrix_world @ inv.P["Hips"].head - perso.location
for fr in range(1, f(DUREE) + 1):
    t = (fr - 1) / FPS
    x = x_canoe(t)
    cano.location = (x, Y_A + 3.2, NIV + 0.32 + 0.03 * math.sin(t * 2.3)); cano.keyframe_insert("location", frame=fr)
    cano.rotation_euler = (R(2) * math.sin(t * 1.7), 0, lacet(t)); cano.keyframe_insert("rotation_euler", frame=fr)
    if t_canoe <= t <= t_mat:
        a = R(35) * math.sin((t - t_pagaie) * 3.2) if t >= t_pagaie else 0
        pagaie.rotation_euler = (R(-25), a, 0); pagaie.location = (-0.35, 0.45 if math.sin((t - t_pagaie) * 1.6) > 0 else -0.45, 0.6)
        pagaie.keyframe_insert("rotation_euler", frame=fr); pagaie.keyframe_insert("location", frame=fr)
    pos, rz, pose, au_sol = perso_at(t)
    inv.poser(pose)
    if pos is None:      # assis dans la pirogue
        perso.parent = None
        ca = cano.matrix_world if False else None
        cz = Vector((x, Y_A + 3.2, NIV + 0.32))
        c, sn = math.cos(lacet(t)), math.sin(lacet(t))
        p = cz + Vector((assis_pos.x * c, assis_pos.x * sn, 0)) - Vector((0, 0, 0.1))
        perso.location = p - Vector((0, 0, _h.z - 0.0)) + Vector((0, 0, 0.12)); perso.rotation_euler = (0, 0, lacet(t))
    else:
        perso.location = pos; perso.rotation_euler = (0, 0, rz)
        if au_sol:
            perso.location.z = pos[2] - inv.au_sol()
    perso.keyframe_insert("location", frame=fr); perso.keyframe_insert("rotation_euler", frame=fr)
    inv.cle(fr)
    p, v, lens = cam_at(t)
    cam.location = p; cam.keyframe_insert("location", frame=fr)
    cvise.location = v; cvise.keyframe_insert("location", frame=fr)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=fr)
visible(perso, 0, t_l0)
for ob in (cam, cvise):
    constant(ob, "location")

rendu(s, samples=12)
lancer(s, os.path.join(ICI, "frames"))

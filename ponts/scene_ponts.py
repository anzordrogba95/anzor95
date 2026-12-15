"""Video 'Comment on a invente le pont' - evolution probleme -> solution.
python scene_ponts.py [--test 1,5,9] [--range 1:1400] [--out DOSSIER] [--save]"""
import sys, os, math, random
sys.path.insert(0, "/home/user/outils")
import bpy, bmesh
from mathutils import Vector, Matrix
from commun import *

DUREE = 58.7
s = init(DUREE, graine=5)

# ------------------------------------------------------------------ materiaux (couleurs vives)
M = dict(
    terrain=mat_terrain(),
    eau=mat_eau("Eau", (0.0, 0.45, 0.85), 0.3),
    bois=mat("Bois", (0.45, 0.22, 0.07), 0.8, bruit=0.5, echelle=30),
    bois_coupe=mat("BoisCoupe", (0.85, 0.62, 0.32), 0.7),
    pierre=mat_pierre("Pierre", (0.85, 0.70, 0.48)),
    pierre_cle=mat_pierre("PierreCle", (0.95, 0.80, 0.50)),
    fleche=mat_emission("Fleche", (1.0, 0.45, 0.0), 2.5),
    acier=mat("AcierRouge", (0.85, 0.08, 0.04), 0.35, metal=0.4),
    acier_flash=mat_emission("Flash", (1.0, 0.85, 0.1), 4.0),
    gris=mat("Gris", (0.55, 0.57, 0.6), 0.5, metal=0.6),
    beton=mat("Beton", (0.78, 0.78, 0.76), 0.8, bruit=0.2),
    tour=mat("Tour", (0.95, 0.35, 0.05), 0.4, metal=0.3),
    cable=mat("Cable", (0.9, 0.3, 0.05), 0.4, metal=0.5),
    route=mat("Route", (0.12, 0.12, 0.13), 0.8, bruit=0.2, echelle=40),
    ligne=mat_emission("Ligne", (1, 1, 0.95), 1.5),
    jaune=mat("Jaune", (1.0, 0.75, 0.0), 0.4),
    lampe=mat_emission("Lampe", (1.0, 0.9, 0.6), 6.0),
    blanc=mat("Blanc", (0.95, 0.95, 0.95), 0.4),
    rouge=mat("Rouge", (0.9, 0.05, 0.05), 0.4),
    bleu=mat("Bleu", (0.05, 0.25, 0.9), 0.4),
    vert=mat("Vert", (0.1, 0.7, 0.2), 0.4),
    peau=mat("Peau", (0.85, 0.55, 0.38), 0.6),
    voile=mat("Voile", (0.98, 0.98, 0.95), 0.6),
    coque=mat("Coque", (0.9, 0.15, 0.1), 0.4),
    tronc=mat("Tronc", (0.35, 0.18, 0.06), 0.9),
    feuilles=mat("Feuilles", (0.10, 0.55, 0.08), 0.8, bruit=0.4, echelle=6),
    feuilles2=mat("Feuilles2", (0.25, 0.65, 0.05), 0.8, bruit=0.4, echelle=6),
    vent=mat_emission("Vent", (0.85, 0.95, 1.0), 2.0),
    eclabousse=mat("Eclabousse", (0.85, 0.95, 1.0), 0.1),
    alerte=mat_emission("Alerte", (1.0, 0.05, 0.05), 5.0),
)
M["eau_mer"] = mat_eau("Mer", (0.0, 0.35, 0.7), 0.15)

def decor(xc, y0, largeur, nb=24, echelle=1.0, ecart=None):
    """Arbres et buissons sur les berges, de part et d'autre de la riviere."""
    for i in range(nb):
        cote = -1 if i % 2 else 1
        d = (ecart or largeur / 2) + random.uniform(2, 25) * echelle
        x = xc + cote * d
        y = y0 + random.uniform(-45, 70) * echelle
        h = random.uniform(3, 6) * echelle
        arbre((x, y, 0), M["tronc"], M["feuilles"] if i % 3 else M["feuilles2"], h, rond=(i % 4 != 0))

M["lit"] = mat("Lit", (0.35, 0.3, 0.22), 0.8)
M["berge"] = mat("Berge", (0.35, 0.28, 0.2), 0.9)
try:
    import realiste as _R
    _R.REMPLACE["Lit"] = lambda m: _R._pbr(m, "river_small_rocks", 2.5, relief=0.6)
    _R.REMPLACE["Berge"] = lambda m: _R._pbr(m, "brown_mud_rocks_01", 3.0, relief=0.8)
    _R.REMPLACE["Terrain"] = lambda m: _R.terrain(m, naturel=True)
except Exception:
    pass

def vallee(nom, xc, poly_rel, niveau_eau, longueur=90, fond=-12, eau_mat=None, cote=40, haut=0.0):
    """Terrain continu (plus de vue en coupe) + eau. La vallee s'etend devant et derriere."""
    cote = max(cote, 600)
    avant = max(longueur, 450)
    poly = [(xc + x, z) for x, z in poly_rel]
    poly = [(xc - cote, haut)] + poly + [(xc + cote, haut), (xc + cote, fond), (xc - cote, fond)]
    arriere = max(longueur, 900)
    t = prisme(nom, poly, -avant, arriere, M["terrain"])
    # lit de la riviere : galets au lieu de l'herbe
    t.data.materials.append(M["lit"]); t.data.materials.append(M["berge"])
    for f in t.data.polygons:
        zs = [t.data.vertices[v].co.z for v in f.vertices]
        if len(f.vertices) != 4 or min(zs) <= fond + 0.1:
            continue
        if max(zs) <= niveau_eau + 0.3:
            f.material_index = 1
        elif max(zs) - min(zs) > 0.05:
            f.material_index = 2
    # rochers et galets le long des berges, devant et derriere
    if "rocher" in globals():
        demi = max(abs(x) for x, z in poly_rel if z >= haut - 0.01) if haut == 0 else 0
        if demi:
            for i in range(int(min(longueur + 60, 140) / 3)):
                cote_ = -1 if i % 2 else 1
                rocher((xc + cote_ * (demi + random.uniform(-0.6, 1.5)), random.uniform(-60, longueur * 0.8), 0.0),
                       random.uniform(0.3, 1.1) * (demi / 6) ** 0.5)
    pr = [(xc + x, z) for x, z in poly_rel]
    pts = [p for p in pr if p[1] <= niveau_eau]
    def inter(a, b):
        (xa, za), (xb, zb) = a, b
        u = (niveau_eau - za) / (zb - za); return (xa + u * (xb - xa), niveau_eau)
    gauche = next(inter(pr[i], pr[i + 1]) for i in range(len(pr) - 1) if pr[i][1] > niveau_eau >= pr[i + 1][1])
    droite = next(inter(pr[i], pr[i + 1]) for i in range(len(pr) - 1) if pr[i][1] <= niveau_eau < pr[i + 1][1])
    eau = prisme(nom + "Eau", [gauche] + pts + [droite], -avant, arriere, eau_mat or M["eau"])
    # sol au-dela, derriere et devant (horizon continu)
    bord = max(abs(x) for x, z in poly_rel)
    boite(nom + "LoinG", xc - 900, xc - bord, arriere, arriere + 1500, haut - 2, haut, M["terrain"])
    boite(nom + "LoinD", xc + bord, xc + 900, arriere, arriere + 1500, haut - 2, haut, M["terrain"])
    boite(nom + "EauLoin", xc - bord, xc + bord, arriere, arriere + 1500, niveau_eau - 2, niveau_eau, eau_mat or M["eau"])
    boite(nom + "LoinAv", xc - 900, xc + 900, -avant - 900, -avant, haut - 2, haut, M["terrain"])
    return t, eau

# ======================================================================== CAMERA
cam, cvise = camera(26)

# ======================================================================== LIEU 1 : ruisseau + tronc
X1 = 0.0
vallee("Ruisseau", X1, [(-2.2, 0), (-1.4, -1.1), (1.4, -1.1), (2.2, 0)], -0.45, longueur=80, fond=-30)
decor(X1, 2, 6, nb=26, echelle=0.8)
for i in range(6):
    sphere("Caillou", (X1 + random.uniform(-6, 6), random.uniform(3, 12), 0.05), random.uniform(0.15, 0.35), M["pierre"], 2)

tronc1 = cylindre("Tronc1", (X1, 3.0, 0.3), 0.3, 6.0, M["bois"], 20, axe="X")
cle(tronc1, "location", 0, (X1 - 0.5, 3.0, 5.0)); cle(tronc1, "rotation_euler", 0, (0.3, math.pi / 2, 0.4))
cle(tronc1, "location", 1.1, (X1, 3.0, 0.3), "BOUNCE", "EASE_OUT")
cle(tronc1, "rotation_euler", 1.1, (0, math.pi / 2, 0))

# l'inventeur (vrai personnage 3D) traverse le ruisseau sur le tronc
import humain as HU
inventeur = HU.charger("Marcheur")
def _pos_marcheur(t):
    if t < 1.75:
        return X1 - 4.5, 0.0
    u = min(1.0, (t - 1.75) / 1.9)
    return X1 - 4.5 + 7.8 * u, u
for fr in range(1, f(4.2) + 1):
    t = (fr - 1) / FPS
    x, u = _pos_marcheur(t)
    sur = max(0.0, min(1.0, (3.25 - abs(x - X1)) / 0.35))   # monte sur le tronc
    zg = 0.6 * sur
    if t < 1.75:
        pose = HU.POSES["debout"]
    else:
        pose = HU.marche((x - (X1 - 4.5)) / 0.75 * math.pi, ampl=1.0)
    inventeur.racine.location = (x, 3.0, zg)
    inventeur.poser(pose)
    inventeur.racine.location.z = zg - inventeur.au_sol()
    inventeur.racine.keyframe_insert("location", frame=fr)
    inventeur.cle(fr)

plan(cam, cvise, 0.0, (X1 + 0.6, -9.5, 2.6), (X1, 4, -0.2))
plan(cam, cvise, 3.69, (X1 + 0.3, -8.0, 2.3), (X1, 4, -0.2))

# ======================================================================== LIEU 2 : riviere, tronc qui casse, voute en pierre
X2 = 2000.0
L2 = 9.0
vallee("Riviere", X2, [(-L2, 0), (-L2 + 1.2, -1.5), (-6, -3.6), (6, -3.6), (L2 - 1.2, -1.5), (L2, 0)], -2.4, longueur=90, fond=-45)
decor(X2, 4, 2 * L2, nb=30)
T_CASSE = 7.25
moities = []
for s_ in (-1, 1):
    piv = vide("Pivot", (X2, 3.0, 0.35))
    demi = cylindre("DemiTronc", (s_ * 5.0, 0, 0), 0.38, 10.0, M["bois"], 20, axe="X", parent=piv)
    cylindre("Cassure", (0, 0, 0), 0.36, 0.05, M["bois_coupe"], 20, axe="X", parent=piv)
    moities.append((s_, piv))
    # flexion puis rupture
    cle(piv, "rotation_euler", 0, (0, 0, 0)); cle(piv, "rotation_euler", 5.8, (0, 0, 0))
    cle(piv, "rotation_euler", 7.0, (0, s_ * -math.radians(-7), 0))
    cle(piv, "rotation_euler", T_CASSE, (0, s_ * -math.radians(-10), 0))
    cle(piv, "rotation_euler", T_CASSE + 0.6, (0, s_ * -math.radians(-62), 0))
    cle(piv, "location", T_CASSE, (X2, 3.0, 0.35))
    cle(piv, "location", T_CASSE + 0.6, (X2 + s_ * 1.5, 3.4, -2.6))
    cle(piv, "location", T_CASSE + 1.3, (X2 + s_ * 1.8, 6.0, -3.4))
    visible(piv, 0, 8.6)
# eclaboussures
for i in range(14):
    g = sphere("Goutte", (X2 + random.uniform(-2.5, 2.5), random.uniform(2, 4.5), -2.4), random.uniform(0.12, 0.25), M["eclabousse"], 2)
    tg = T_CASSE + 0.55
    cle(g, "scale", 0, (0, 0, 0)); cle(g, "scale", tg, (0, 0, 0)); cle(g, "scale", tg + 0.15, (1, 1, 1))
    cle(g, "location", tg, (g.location.x, g.location.y, -2.4))
    cle(g, "location", tg + 0.5, (g.location.x + random.uniform(-1.5, 1.5), g.location.y, -2.4 + random.uniform(1.0, 2.5)))
    cle(g, "location", tg + 0.9, (g.location.x + random.uniform(-2, 2), g.location.y, -2.6))
    cle(g, "scale", tg + 0.9, (0.6, 0.6, 0.6)); cle(g, "scale", tg + 1.0, (0, 0, 0))

# voute : segment d'arc passant par (+-8.6, -1.2) et (0, 4.0)
SPR, RISE = 8.6, 5.2
R_ARC = (SPR ** 2 + RISE ** 2) / (2 * RISE); ZC = 4.0 - R_ARC; ZS = -1.2
a_max = math.asin(SPR / R_ARC)
EPV = 1.1
NV = 17
Y_A0, Y_A1 = 0.1, 4.6
def pt_arc(a, r):
    return (X2 + r * math.sin(a), ZC + r * math.cos(a))
claveaux = []
ordre = []
for i in range(NV):
    a0 = -a_max + 2 * a_max * i / NV; a1 = -a_max + 2 * a_max * (i + 1) / NV
    gap = 0.012
    poly = [pt_arc(a0 + gap, R_ARC), pt_arc(a1 - gap, R_ARC), pt_arc(a1 - gap, R_ARC + EPV), pt_arc(a0 + gap, R_ARC + EPV)]
    c = sum(p[0] for p in poly) / 4, sum(p[1] for p in poly) / 4
    cl = prisme(f"Claveau{i}", poly, Y_A0, Y_A1, M["pierre_cle"] if i == NV // 2 else M["pierre"], origine=(c[0], 2.3, c[1]))
    claveaux.append(cl)
# pose alternee gauche/droite vers la cle de voute
idx = []
for k in range(NV // 2):
    idx += [k, NV - 1 - k]
idx.append(NV // 2)
T_ARC0, T_ARC1 = 8.6, 10.6
for n, i in enumerate(idx):
    t = T_ARC0 + (T_ARC1 - T_ARC0) * n / len(idx)
    cl = claveaux[i]
    final = cl.location.copy()
    cle(cl, "location", 0, final + Vector((0, 0, 6))); cle(cl, "location", t, final + Vector((0, 0, 6)))
    cle(cl, "location", t + 0.25, final, "BACK", "EASE_OUT")
    visible(cl, t)
# tympans + tablier
haut = 5.4
def contour_ext(n=24):
    return [pt_arc(-a_max + 2 * a_max * k / n, R_ARC + EPV) for k in range(n + 1)]
ce = contour_ext()
tymp = prisme("Tympan", [(X2 - SPR - 2.2, ZS), (X2 - SPR - 2.2, haut)] + [(X2 + SPR + 2.2, haut), (X2 + SPR + 2.2, ZS)] + list(reversed(ce))[0:0] + [],
              Y_A0, Y_A1, M["pierre"])
# tympan = rectangle moins l'intrados : on le construit a la main (dessus de l'arc)
bpy.data.objects.remove(tymp)
gauche = [(X2 - SPR - 2.4, ZS - 1.0), (X2 - SPR - 2.4, haut)]
droite = [(X2 + SPR + 2.4, haut), (X2 + SPR + 2.4, ZS - 1.0)]
intrados = [pt_arc(a_max - 2 * a_max * k / 24, R_ARC + EPV) for k in range(25)]
tymp = prisme("Tympan", gauche + droite + intrados, Y_A0 + 0.05, Y_A1 - 0.05, M["pierre"])
tablier2 = boite("Tablier2", X2 - SPR - 3, X2 + SPR + 3, Y_A0 - 0.1, Y_A1 + 0.1, haut, haut + 0.35, M["pierre_cle"])
for o in (tymp, tablier2):
    o.location.z -= 0
    cle(o, "scale", 0, (1, 1, 0)); cle(o, "scale", T_ARC1 + 0.1, (1, 1, 0))
    cle(o, "scale", T_ARC1 + 0.6, (1, 1, 1), "BACK", "EASE_OUT")
    visible(o, T_ARC1 + 0.1)
tymp.data.transform(Matrix.Translation((0, 0, -ZS + 1.0))); tymp.location = (0, 0, ZS - 1.0)
tablier2.data.transform(Matrix.Translation((0, 0, -ZS))); tablier2.location = (0, 0, ZS)
# fleches : les forces suivent l'arc puis descendent dans les berges
for side in (-1, 1):
    for k in range(3):
        fl = fleche(f"Force{side}{k}", M["fleche"], 2.0, 0.16)
        t0 = 11.0 + k * 0.9
        chemin = []
        for j in range(9):
            a = side * a_max * j / 8
            px, pz = pt_arc(a, R_ARC + EPV / 2)
            chemin.append(Vector((px, -0.6, pz)))
        # prolongement dans la berge (vers le bas et l'exterieur)
        chemin.append(chemin[-1] + Vector((side * 1.6, 0, -2.2)))
        chemin.append(chemin[-1] + Vector((side * 1.2, 0, -1.8)))
        for j in range(len(chemin) - 1):
            t = t0 + j * 0.32
            d = chemin[j + 1] - chemin[j]
            fl.location = chemin[j]; fl.keyframe_insert("location", frame=f(t))
            orienter(fl, d); fl.keyframe_insert("rotation_quaternion", frame=f(t))
        cle(fl, "scale", 0, (0, 0, 0)); cle(fl, "scale", t0 - 0.05, (0, 0, 0)); cle(fl, "scale", t0 + 0.15, (1, 1, 1))
        tf = t0 + (len(chemin) - 1) * 0.32
        cle(fl, "scale", tf, (1, 1, 1)); cle(fl, "scale", tf + 0.25, (0, 0, 0))
        visible(fl, t0 - 0.05, tf + 0.3)

plan(cam, cvise, 3.7, (X2 - 7.0, -6.0, 1.6), (X2 - 6.0, 4, 0.2), coupe=True)
plan(cam, cvise, 5.4, (X2, -24.0, 3.5), (X2, 4, -0.6))
plan(cam, cvise, 8.4, (X2, -25.0, 4.0), (X2, 4, 0.0))
plan(cam, cvise, 11.0, (X2 + 1, -23.5, 4.5), (X2, 4, 1.0))
plan(cam, cvise, 15.85, (X2 + 2, -21.5, 5.0), (X2, 4, 1.0))

# ======================================================================== LIEU 3 : fleuve large, arches multiples -> treillis
X3 = 4000.0
W3 = 30.0
vallee("Fleuve", X3, [(-W3, 0), (-W3 + 2, -2.0), (-W3 + 5, -6.5), (W3 - 5, -6.5), (W3 - 2, -2.0), (W3, 0)], -2.6, longueur=120, fond=-80)
decor(X3, 4, 2 * W3, nb=40, echelle=1.4)
# pont a 5 arches
NA = 5; PORTEE = (2 * W3) / NA
H3 = 3.5
arches = []
for k in range(NA):
    x0 = X3 - W3 + k * PORTEE; x1 = x0 + PORTEE; xm = (x0 + x1) / 2
    r = PORTEE / 2 - 1.0
    n = 16
    intr = [(xm - r * math.cos(math.pi * j / n), 0.3 + r * 0.6 * math.sin(math.pi * j / n)) for j in range(n + 1)]
    poly = [(x0, -7), (x0, H3)] + [(x1, H3), (x1, -7)] + list(reversed(intr))[0:0]
    poly = [(x0, -7.0), (x0, H3), (x1, H3), (x1, -7.0), (xm + r, -7.0)] + list(reversed(intr)) + [(xm - r, -7.0)]
    # polygone : rectangle avec l'arche evidee (intrados reliant les deux piles)
    poly = [(x0, -7.0), (x0, H3), (x1, H3), (x1, -7.0), (x1 - 1.0, -7.0)] + \
           [(xm + r * math.cos(math.pi * j / n), 0.3 + r * 0.6 * math.sin(math.pi * j / n)) for j in range(n + 1)] + \
           [(x0 + 1.0, -7.0)]
    ar = prisme(f"Arche{k}", poly, 0.2, 5.2, M["pierre"], origine=(xm, 2.7, -7.0))
    arches.append(ar)
    t = 16.0 + k * 0.35
    cle(ar, "scale", 0, (1, 1, 0)); cle(ar, "scale", t, (1, 1, 0))
    cle(ar, "scale", t + 0.4, (1, 1, 1), "BACK", "EASE_OUT")
    # les arches s'enfoncent pour laisser place au treillis
    cle(ar, "location", 21.5, (xm, 2.7, -7.0)); cle(ar, "location", 22.3, (xm, 2.7, -20.0))
    visible(ar, t, 22.3)
tab3 = boite("Tablier3", X3 - W3, X3 + W3, 0.1, 5.3, H3, H3 + 0.4, M["pierre_cle"])
visible(tab3, 17.8, 21.6)
# bateau
def bateau(nom, longueur=6.0):
    b = vide(nom)
    prisme("Coque", [(-1.2, 0), (1.2, 0), (1.6, 1.0), (-1.6, 1.0)], -longueur / 2, longueur / 2, M["coque"], parent=b)
    boite("Pont", -1.5, 1.5, -longueur / 2 + 0.2, longueur / 2 - 0.2, 1.0, 1.1, M["blanc"], parent=b)
    boite("Cabine", -1.0, 1.0, -0.6, 1.4, 1.1, 2.0, M["blanc"], parent=b)
    boite("Hublots", -1.02, 1.02, -0.4, 1.2, 1.4, 1.75, M["bleu"], parent=b)
    return b
bat = bateau("Bateau")
xp = X3 - W3 + 2 * PORTEE  # une pile
cle(bat, "location", 0, (xp, 70, -2.7)); cle(bat, "location", 18.3, (xp, 55, -2.7))
cle(bat, "location", 20.7, (xp, 8.4, -2.7))
cle(bat, "location", 20.95, (xp, 9.6, -2.7)); cle(bat, "location", 21.4, (xp, 9.2, -2.7))
cle(bat, "rotation_euler", 20.7, (0, 0, 0)); cle(bat, "rotation_euler", 20.85, (0.12, 0.05, 0.05))
cle(bat, "rotation_euler", 21.2, (-0.05, 0, -0.02)); cle(bat, "rotation_euler", 21.5, (0, 0, 0))
# alerte rouge sur la pile
al = boite("Alerte", xp - 1.2, xp + 1.2, 0.1, 0.15, -2.6, H3, M["alerte"])
visible(al, 20.75, 21.3)
# passage sous le treillis
cle(bat, "location", 24.6, (xp + 6, 9.2, -2.7))
cle(bat, "location", 27.7, (xp + 6, -12, -2.7))
cle(bat, "rotation_euler", 22.0, (0, 0, 0)); cle(bat, "rotation_euler", 24.6, (0, 0, 0))

# treillis Warren
NP = 12; DX = 2 * W3 / NP; HT = 7.0
membres = []
for side_y in (0.2, 5.2):
    for k in range(NP):
        x0 = X3 - W3 + k * DX; x1 = x0 + DX
        membres.append(((x0, side_y, 0.3), (x1, side_y, 0.3), "bas"))
        if k < NP - 1:
            membres.append(((x0 + DX / 2, side_y, HT), (x1 + DX / 2, side_y, HT), "haut"))
        membres.append(((x0, side_y, 0.3), (x0 + DX / 2, side_y, HT), "diag"))
        membres.append(((x0 + DX / 2, side_y, HT), (x1, side_y, 0.3), "diag"))
for k in range(NP):
    xm = X3 - W3 + k * DX + DX / 2
    membres.append(((xm, 0.2, HT), (xm, 5.2, HT), "trav"))
T_TR0, T_TR1 = 22.3, 24.4
groupes = {}
for a, b, typ in membres:
    xm = (a[0] + b[0]) / 2
    cle_t = round((xm - (X3 - W3)) / (2 * W3) * 10)
    groupes.setdefault(cle_t, []).append((a, b))
for g, segs in sorted(groupes.items()):
    t = T_TR0 + (T_TR1 - T_TR0) * g / 10
    xm = X3 - W3 + g / 10 * 2 * W3
    ob = barres(f"Treillis{g}", segs, 0.18, M["acier"], 8, origine=(xm, 2.7, 0.3))
    pop(ob, t, 0.35)
tab3b = boite("TablierTreillis", X3 - W3, X3 + W3, 0.0, 5.4, 0.1, 0.45, M["route"])
visible(tab3b, T_TR0)
# triangles qui s'illuminent (vague jaune)
NT = 2 * NP - 1
for k in range(NP):
    x0 = X3 - W3 + k * DX
    for (a, b, c) in (((x0, 0.0, 0.5), (x0 + DX / 2, 0.0, HT - 0.2), (x0 + DX, 0.0, 0.5)),):
        tri = barres("Tri", [(a, b), (b, c), (c, a)], 0.2, M["acier_flash"], 8)
        tc = 24.6 + k * 0.2
        visible(tri, tc, tc + 0.5)

plan(cam, cvise, 15.9, (X3 + 4, -62.0, 9.0), (X3, 10, -1.0), coupe=True)
plan(cam, cvise, 18.3, (X3 + 2, -58.0, 8.0), (X3, 10, -1.0))
plan(cam, cvise, 20.0, (xp + 14, -28.0, 6.0), (xp, 6, -0.5))
plan(cam, cvise, 21.5, (xp + 12, -32.0, 7.0), (xp, 6, 0))
plan(cam, cvise, 22.4, (X3 + 3, -64.0, 11.0), (X3, 8, 1.0))
plan(cam, cvise, 27.75, (X3 - 3, -60.0, 9.0), (X3, 8, 1.0))

# ======================================================================== LIEU 4 : detroit geant
X4 = 7000.0
FAL = 22.0     # hauteur des falaises
BORD = 72.0    # demi-largeur du detroit
prof = [(-BORD, FAL), (-BORD + 4, 8), (-BORD + 8, -2), (-BORD + 16, -14), (BORD - 16, -14), (BORD - 8, -2), (BORD - 4, 8), (BORD, FAL)]
vallee("Detroit", X4, prof, 0.0, longueur=500, eau_mat=M["eau_mer"], cote=320, haut=FAL, fond=-200)
mer = None  # la mer continue deja dans vallee()
for i in range(40):
    side = -1 if i % 2 else 1
    x = X4 + side * random.uniform(BORD + 12, BORD + 130)
    arbre((x, random.uniform(20, 300), FAL), M["tronc"], M["feuilles"] if i % 3 else M["feuilles2"], random.uniform(6, 11), rond=(i % 3 != 0))

YD0, YD1 = -0.3, 13.0     # largeur du tablier
ZD = FAL                   # niveau du tablier
# --- treillis en porte-a-faux qui s'affaisse puis tombe
T_PF0, T_PF1, T_CHUTE = 27.9, 30.9, 31.4
for side in (-1, 1):
    d = -side
    parent = vide("PF", (X4 + side * BORD, 6.3, ZD))
    for k in range(6):
        seg = vide(f"Seg{k}", (d * (10.0 if k else 0.0), 0, 0), parent=parent)
        segs = []
        for yy in (-6.0, 6.0):
            segs += [((0, yy, 0), (d * 10, yy, 0)), ((0, yy, 7), (d * 10, yy, 7)),
                     ((0, yy, 0), (d * 5, yy, 7)), ((d * 5, yy, 7), (d * 10, yy, 0)), ((0, yy, 0), (0, yy, 7))]
        segs += [((d * 5, -6, 7), (d * 5, 6, 7)), ((0, -6, 0), (0, 6, 0))]
        b = barres("PFbarres", segs, 0.55, M["acier"], 8, parent=seg)
        t = T_PF0 + k * 0.45
        pop(seg, t, 0.3)
        # affaissement progressif
        cle(seg, "rotation_euler", t, (0, 0, 0))
        cle(seg, "rotation_euler", T_PF1, (0, d * math.radians(2.0 + k * 0.6), 0))
        cle(seg, "rotation_euler", T_CHUTE, (0, d * math.radians(3.5 + k * 0.8), 0))
        parent_seg = seg
        parent = seg
    # chute
root_pf = [o for o in bpy.data.objects if o.name.startswith("PF") and o.type == "EMPTY" and o.parent is None]
for r_ in root_pf:
    side = -1 if r_.location.x > X4 else 1
    cle(r_, "rotation_euler", T_CHUTE, (0, 0, 0))
    cle(r_, "rotation_euler", T_CHUTE + 1.4, (0, side * math.radians(70), 0), "QUAD", "EASE_IN")
    visible(r_, 0, 33.0)
for i in range(20):
    g = sphere("Gerbe", (X4 + random.uniform(-40, 40), random.uniform(0, 12), 0), random.uniform(0.6, 1.4), M["eclabousse"], 2)
    tg = 32.5 + random.random() * 0.3
    cle(g, "scale", 0, (0, 0, 0)); cle(g, "scale", tg, (0, 0, 0)); cle(g, "scale", tg + 0.2, (1, 1, 1))
    cle(g, "location", tg, (g.location.x, g.location.y, 0))
    cle(g, "location", tg + 0.6, (g.location.x, g.location.y, random.uniform(5, 12)))
    cle(g, "location", tg + 1.1, (g.location.x, g.location.y, -1))
    cle(g, "scale", tg + 1.1, (0, 0, 0))

# --- pont suspendu
XT = 45.0; ZT = 70.0; XA = 112.0
T_TOUR = (33.3, 35.0)
for side in (-1, 1):
    tour = vide("Tour", (X4 + side * XT, 0, -14))
    for yy in (YD0 - 0.4, YD1 + 0.4):
        boite("Pied", -1.4, 1.4, yy - 1.0, yy + 1.0, 0, ZT + 14 + 2, M["tour"], parent=tour)
    for zz in (ZD + 14 - 2.5 + 14, ZT + 14):
        boite("Traverse", -1.2, 1.2, YD0 - 1.0, YD1 + 1.0, zz - 1.2 - 14 + 14, zz + 1.0 - 14 + 14, M["tour"], parent=tour)
    boite("Socle", -4, 4, YD0 - 3, YD1 + 3, -2, 15, M["beton"], parent=tour)
    cle(tour, "scale", 0, (1, 1, 0)); cle(tour, "scale", T_TOUR[0], (1, 1, 0))
    cle(tour, "scale", T_TOUR[1], (1, 1, 1), "BACK", "EASE_OUT")
    visible(tour, T_TOUR[0])

def z_cable(x):
    """Altitude du cable principal (x relatif)."""
    ax = abs(x)
    if ax <= XT:
        return 27.0 + (ZT - 27.0) * (x / XT) ** 2
    if ax <= XA:  # travee laterale : de la tour vers l'ancrage au sol
        u = (ax - XT) / (XA - XT)
        return ZT + (FAL - ZT) * u + (-6.0) * u * (1 - u)
    return FAL - (ax - XA) * 0.9  # sous terre vers le massif d'ancrage
T_CAB = (35.0, 37.4)
cables = []
for yy in (YD0 - 0.1, YD1):
    pts = [(X4 + x, yy, z_cable(x)) for x in [(-XA - 12) + k * 2.0 for k in range(int((2 * XA + 24) / 2.0) + 1)]]
    cb = courbe("CablePrincipal", pts, 0.55, M["cable"])
    cb.data.bevel_factor_mapping_end = "SPLINE"
    cb.data.bevel_factor_end = 0.0; cb.data.keyframe_insert("bevel_factor_end", frame=1)
    cb.data.keyframe_insert("bevel_factor_end", frame=f(T_CAB[0]))
    cb.data.bevel_factor_end = 1.0; cb.data.keyframe_insert("bevel_factor_end", frame=f(T_CAB[1]))
    cables.append(cb)
# massifs d'ancrage (visibles dans la coupe)
T_ANC = 37.7
for side in (-1, 1):
    xa_ = X4 + side * (XA + 9)
    an = boite("Ancrage", xa_ - 5, xa_ + 5, -0.9, YD1 + 2, FAL - 16, FAL - 7, M["beton"], origine=(xa_, 6, FAL - 11.5))
    pop(an, T_ANC + (0.3 if side > 0 else 0), 0.4)
    fl = fleche("ForceAncrage", M["fleche"], 6.0, 0.35)
    fl.location = (X4 + side * (XA - 2), -1.2, FAL + 3)
    orienter(fl, (side * 1.0, 0, -0.85))
    pop(fl, T_ANC + 0.2, 0.3, (1, 1, 1), t_fin=39.4)
    visible(fl, T_ANC + 0.1, 39.8)

# tablier en segments (pour la torsion) + suspentes
T_SUS = (39.3, 41.8)
NS = 18
dxs = 2 * XT / NS
segments = []
for k in range(NS):
    xm = -XT + dxs * (k + 0.5)
    seg = vide(f"Tab{k}", (X4 + xm, (YD0 + YD1) / 2, ZD))
    plat = boite("Plat", -dxs / 2 - 0.02, dxs / 2 + 0.02, YD0 - (YD0 + YD1) / 2, YD1 - (YD0 + YD1) / 2, -1.2, 0.0, M["route"], parent=seg)
    # profil aile d'avion (section dans YZ), extrude selon X
    demi = (YD1 - YD0) / 2 + 1.0
    prof_aile = [(-demi, -0.3), (-demi * 0.6, 0.15), (0, 0.25), (demi * 0.6, 0.15), (demi, -0.3), (demi * 0.7, -1.3), (-demi * 0.7, -1.3)]
    me = bpy.data.meshes.new("Aile"); bm = bmesh.new()
    a_ = [bm.verts.new((-dxs / 2 - 0.02, y, z)) for y, z in prof_aile]
    b_ = [bm.verts.new((dxs / 2 + 0.02, y, z)) for y, z in prof_aile]
    bm.faces.new(a_); bm.faces.new(list(reversed(b_)))
    for i in range(len(a_)):
        j = (i + 1) % len(a_); bm.faces.new([a_[i], a_[j], b_[j], b_[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    aile = nouveau("Aile", me, M["gris"], parent=seg); lisse(aile)
    route_aile = boite("RouteAile", -dxs / 2 - 0.02, dxs / 2 + 0.02, YD0 - (YD0 + YD1) / 2 + 0.5, YD1 - (YD0 + YD1) / 2 - 0.5, 0.2, 0.3, M["route"], parent=seg)
    # suspentes
    for yy in (YD0 - 0.1, YD1):
        zc = z_cable(xm)
        barres("Suspente", [((0, yy - (YD0 + YD1) / 2, 0.0), (0, yy - (YD0 + YD1) / 2, zc - ZD))], 0.12, M["cable"], 6, parent=seg)
    segments.append((seg, plat, aile, route_aile, xm))
    # montee depuis la mer, du centre vers les tours
    ordre_k = abs(k - (NS - 1) / 2) / ((NS - 1) / 2)
    t = T_SUS[0] + ordre_k * (T_SUS[1] - T_SUS[0] - 0.4)
    cle(seg, "location", 0, (X4 + xm, (YD0 + YD1) / 2, -3)); cle(seg, "location", t, (X4 + xm, (YD0 + YD1) / 2, -3))
    cle(seg, "location", t + 0.45, (X4 + xm, (YD0 + YD1) / 2, ZD), "BACK", "EASE_OUT")
    visible(seg, t)
# travees laterales (tour -> falaise)
for side in (-1, 1):
    tl = boite("TravLat", X4 + side * XT, X4 + side * (BORD + 1), YD0, YD1, ZD - 1.2, ZD, M["route"])
    visible(tl, T_SUS[0] + 1.0)
    rl = boite("RouteSol", X4 + side * (BORD + 1), X4 + side * 300, YD0, YD1, FAL - 0.1, FAL + 0.02, M["route"])
    visible(rl, T_SUS[0] + 1.0)
    sl = []
    for x in [XT + 5 * k for k in range(1, 6)]:
        for yy in (YD0 - 0.1, YD1):
            sl.append(((X4 + side * x, yy, ZD), (X4 + side * x, yy, z_cable(x))))
    sus_lat = barres("SuspLat", sl, 0.12, M["cable"], 6)
    visible(sus_lat, T_SUS[0] + 1.0)

# --- vent, torsion et ondulation
T_VENT = 42.4
T_TOR = (44.4, 47.6)      # "it starts to twist... and wave"
T_CALME = (47.7, 48.6)
T_AERO = (48.6, 49.6)
for k, (seg, plat, aile, route_aile, xm) in enumerate(segments):
    u = (xm + XT) / (2 * XT)
    for fr in range(f(T_TOR[0] - 0.3), f(T_CALME[1]) + 1):
        t = (fr - 1) / FPS
        if t < T_TOR[0]:
            amp_t, amp_o = 0.0, 0.0
        elif t < 45.9:
            amp_t, amp_o = min(1, (t - T_TOR[0]) / 0.8), 0.0
        elif t < T_CALME[0]:
            amp_t, amp_o = 1.0, min(1, (t - 45.9) / 0.6)
        else:
            dec = max(0.0, 1 - (t - T_CALME[0]) / (T_CALME[1] - T_CALME[0]))
            amp_t, amp_o = dec, dec
        tors = amp_t * math.radians(13) * math.sin(math.pi * u) * math.sin(2 * math.pi * 1.1 * t)
        onde = amp_o * 2.2 * math.sin(2 * math.pi * u * 1.0 - 2 * math.pi * 0.9 * t) * math.sin(math.pi * u)
        seg.rotation_euler = (tors, 0, 0); seg.keyframe_insert("rotation_euler", frame=fr)
        seg.location = (X4 + xm, (YD0 + YD1) / 2, ZD + onde); seg.keyframe_insert("location", frame=fr)
    # changement de profil : plat -> aile
    cle(plat, "scale", 0, (1, 1, 1)); cle(plat, "scale", T_AERO[0], (1, 1, 1)); cle(plat, "scale", T_AERO[0] + 0.4, (1, 0, 0))
    visible(plat, 0, T_AERO[0] + 0.4)
    ta = T_AERO[0] + 0.25 + 0.04 * k
    for o in (aile, route_aile):
        cle(o, "scale", 0, (1, 0, 0)); cle(o, "scale", ta, (1, 0, 0)); cle(o, "scale", ta + 0.4, (1, 1, 1), "BACK", "EASE_OUT")
        visible(o, ta)
# trainees de vent
for i in range(16):
    x = X4 + random.uniform(-XT + 3, XT - 3)
    z = ZD + random.uniform(-1.5, 3.5)
    tr = cylindre("Vent", (x, -40, z), 0.08, 9.0, M["vent"], 6, axe="Y")
    t0 = T_VENT + random.uniform(0, 1.2)
    periode = 1.6
    t = t0
    while t < 52.0:
        cle(tr, "location", t, (x, -45, z), "LINEAR"); cle(tr, "location", t + periode - 0.01, (x, 55, z), "LINEAR")
        cle(tr, "location", t + periode, (x, -45, z), "CONSTANT")
        t += periode
    visible(tr, t0, 52.0)
    bpy.data.objects.remove(tr, do_unlink=True)  # trainees blanches retirees (ressemblaient a des bugs)

# --- finitions : lignes, lampadaires, voitures, mouettes
T_LIGNES, T_LAMPES, T_VOIT, T_MOU = 52.4, 52.9, 52.5, 53.8
lignes = []
for k in range(-26, 27):
    x = X4 + k * 4.0
    if abs(k * 4.0) > BORD + 30:
        continue
    lignes.append(boite("Ligne", x - 1.2, x + 1.2, (YD0 + YD1) / 2 - 0.12, (YD0 + YD1) / 2 + 0.12, ZD + 0.31, ZD + 0.34, M["ligne"]))
for i, l in enumerate(lignes):
    visible(l, T_LIGNES + 0.01 * i)
for k in range(-12, 13):
    x = X4 + k * 8.0
    for yy, s_ in ((YD0 + 0.3, 1), (YD1 - 0.3, -1)):
        p = vide("Lampadaire", (x, yy, ZD + 0.3))
        cylindre("Mat", (0, 0, 3.0), 0.09, 6.0, M["gris"], 8, parent=p)
        boite("Bras", -0.08, 0.08, 0, s_ * 1.2, 5.9, 6.05, M["gris"], parent=p) if s_ > 0 else boite("Bras", -0.08, 0.08, -1.2, 0, 5.9, 6.05, M["gris"], parent=p)
        sphere("Lumiere", (0, s_ * 1.2, 5.85), 0.28, M["lampe"], 2, parent=p)
        pop(p, T_LAMPES + 0.03 * (k + 12), 0.3)
couleurs_voit = [M["rouge"], M["bleu"], M["jaune"], M["blanc"], M["vert"]]
for i in range(10):
    v = vide("Voiture")
    m_ = couleurs_voit[i % 5]
    boite("Caisse", -2.1, 2.1, -0.9, 0.9, 0.35, 1.15, m_, parent=v)
    boite("Toit", -1.1, 1.0, -0.8, 0.8, 1.15, 1.75, m_, parent=v)
    boite("Vitres", -1.15, 1.05, -0.82, 0.82, 1.2, 1.65, M["route"], parent=v)
    for wx in (-1.3, 1.3):
        for wy in (-0.9, 0.9):
            cylindre("Roue", (wx, wy, 0.38), 0.38, 0.25, M["route"], 12, axe="Y", parent=v)
    sens = 1 if i % 2 else -1
    yv = (YD0 + YD1) / 2 + (-2.6 if sens > 0 else 2.6)
    x0 = X4 - sens * (130 + i * 14)
    v.rotation_euler = (0, 0, 0 if sens > 0 else math.pi)
    cle(v, "location", T_VOIT, (x0, yv, ZD + 0.3), "LINEAR")
    cle(v, "location", DUREE, (x0 + sens * 95, yv, ZD + 0.3), "LINEAR")
    visible(v, T_VOIT)
# mouettes
for i in range(7):
    m = vide("Mouette")
    for s_ in (-1, 1):
        me = bpy.data.meshes.new("AileM"); bm = bmesh.new()
        v_ = [bm.verts.new(p) for p in ((0, 0, 0), (0.25, s_ * 1.1, 0.25), (-0.25, s_ * 1.1, 0.25))]
        bm.faces.new(v_); bm.to_mesh(me); bm.free()
        a = nouveau("AileM", me, M["blanc"], parent=m)
        for fr in range(f(T_MOU), f(DUREE) + 1, 3):
            a.rotation_euler = (s_ * math.radians(25 * math.sin(fr * 0.9 + i)), 0, 0)
            a.keyframe_insert("rotation_euler", frame=fr)
    sphere("CorpsM", (0, 0, 0), 0.22, M["blanc"], 2, parent=m).scale = (2.2, 1, 1)
    m.scale = (2.2, 2.2, 2.2)
    xs0 = X4 - 70 + random.uniform(-10, 10); zs0 = ZD + 15 + random.uniform(-4, 8); ys0 = random.uniform(-25, -10)
    cle(m, "location", T_MOU, (xs0, ys0, zs0), "LINEAR")
    cle(m, "location", DUREE, (xs0 + 75 + random.uniform(-10, 10), ys0 + random.uniform(-5, 10), zs0 + random.uniform(-3, 3)), "LINEAR")
    visible(m, T_MOU)

# --- cameras lieu 4
plan(cam, cvise, 27.8, (X4 - 10, -175, 55), (X4 - 10, 8, 16), coupe=True)
plan(cam, cvise, 31.0, (X4 - 5, -165, 50), (X4 - 5, 8, 12))
plan(cam, cvise, 33.1, (X4 - 5, -160, 46), (X4, 8, 10))
plan(cam, cvise, 33.2, (X4 - 40, -175, 60), (X4, 10, 30))
plan(cam, cvise, 37.6, (X4 - 75, -165, 50), (X4 - 60, 10, 22))
plan(cam, cvise, 39.3, (X4 - 30, -175, 55), (X4, 10, 30))
plan(cam, cvise, 42.2, (X4 + 25, -70, 35), (X4, 10, ZD + 2), coupe=True)
plan(cam, cvise, 47.6, (X4 + 18, -62, 32), (X4, 10, ZD + 2))
plan(cam, cvise, 52.2, (X4 + 14, -50, 30), (X4 - 10, 10, ZD + 4))
plan(cam, cvise, 55.2, (X4 + 8, -150, 70), (X4, 10, 30))
plan(cam, cvise, DUREE, (X4 + 30, -200, 80), (X4, 10, 30))

# ======================================================================== lumiere + rendu
ciel_vif(1.0)
soleil(4.0, (48, -28, -35))
rendu(s, samples=12)
# version 45 s : tout le film accelere (facteur 300/230 = 1,304)
if os.environ.get("ACCEL") == "1":
    s.render.frame_map_old, s.render.frame_map_new = 300, 230
lancer(s, "/home/user/ponts/frames", blend="/home/user/ponts/scene_ponts.blend")

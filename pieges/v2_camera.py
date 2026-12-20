# v2 : chronologie de la nouvelle voix + camera "au rythme du recit" (execute dans scene_pieges.py)
REMAP = json.load(open(os.path.join(ICI, "remap.json")))
NOUVEAU = (39.7, 50.15, 101.0)            # segment nouveau (planche a clous, fil-piege) : temps de scene 101+
DUREE_V2 = 94.15
NF2 = int(round(DUREE_V2 * FPS)) + 1
BORNES = [6.0, 8.4, NOUVEAU[0], NOUVEAU[1]]
def _seg(sg, t):
    if t <= sg[0][0]: return sg[0][1] - (sg[0][0] - t)
    for (t0, o0), (t1, o1) in zip(sg, sg[1:]):
        if t0 <= t <= t1: return o0 + (o1 - o0) * (t - t0) / (t1 - t0)
    return sg[-1][1] + (t - sg[-1][0])
def g(t):
    """temps de la nouvelle video -> temps de scene"""
    if t < BORNES[0]: return _seg(REMAP[0], t)
    if t < BORNES[1]: return _seg(REMAP[1], t)
    if t < BORNES[2]: return _seg(REMAP[2], t)
    if t < BORNES[3]: return NOUVEAU[2] + (t - NOUVEAU[0])
    return _seg(REMAP[3], t)
# ------------------------------------------------------------------ nouveaux pieges (temps de scene 101 -> 112)
XP, XF = -4.8, -6.6                        # planche a clous, fil-piege
bois = M["baton"]
acier = mat("Clou", (0.25, 0.23, 0.2), 0.45, metal=1.0)
planche = vide("PlancheClous", (XP, 0.0, Z0 + 0.012))
boite("Planche", -0.45, 0.45, -0.14, 0.14, -0.012, 0.012, bois, parent=planche)
for i in range(7):
    for j in range(3):
        c_ = cylindre("Clou", (-0.36 + i * 0.12, -0.09 + j * 0.09, 0.045), 0.0035, 0.07, acier, 6, r_haut=0.0005, parent=planche)
fenetres(planche, [(102.6, 130)])
cle(planche, "location", 0, (XP, 0.0, Z0 + 0.15), "CONSTANT")
cle(planche, "location", 102.6, (XP, 0.0, Z0 + 0.15)); cle(planche, "location", 103.1, (XP, 0.0, Z0 + 0.012))
cle(planche, "location", 105.0, (XP, 0.0, Z0 + 0.012)); cle(planche, "location", 105.5, (XP, 0.0, Z0 - 0.09))
boue = boite("BoueCache", XP - 0.55, XP + 0.55, -0.24, 0.24, Z0 - 0.02, Z0 + 0.006, M["piste"])
dcb = boue.modifiers.new("ss", "SUBSURF"); dcb.levels = 2; dcb.render_levels = 2
fenetres(boue, [(105.3, 130)])
cle(boue, "scale", 0, (1, 1, 1), "CONSTANT"); cle(boue, "scale", 105.3, (1, 0.02, 1)); cle(boue, "scale", 105.9, (1, 1, 1))
boue.data.transform(Matrix.Translation((-XP, 0, 0))); boue.location = (XP, 0, 0)
# fil-piege : deux piquets, fil tendu a hauteur de cheville, boite de conserve avec la grenade
zf1, zf2 = relief(XF, -0.85), relief(XF, 0.98)
fil_grp = vide("FilPiege", (0, 0, 0))
cylindre("Piquet", (XF, -0.85, zf1 + 0.1), 0.012, 0.26, M["baton"], 8, parent=fil_grp)
cylindre("Piquet", (XF, 1.12, zf2 + 0.1), 0.012, 0.26, M["baton"], 8, parent=fil_grp)
courbe("Fil", [(XF, -0.85, zf1 + 0.12), (XF, 0.1, Z0 + 0.118), (XF, 0.98, zf2 + 0.13)], 0.0012, mat("FilM", (0.55, 0.55, 0.5), 0.35, metal=0.6), parent=fil_grp)
conserve = cylindre("Conserve", (XF, 1.0, zf2 + 0.06), 0.04, 0.12, mat("Rouille", (0.35, 0.2, 0.1), 0.6, metal=0.5), 20, parent=fil_grp)
sphere("Grenade", (XF, 1.0, zf2 + 0.12), 0.03, mat("Olive", (0.1, 0.12, 0.06), 0.6), 2, parent=fil_grp)
boite("Levier", XF - 0.006, XF + 0.006, 0.985, 1.015, zf2 + 0.14, zf2 + 0.17, acier, parent=fil_grp)
fenetres(fil_grp, [(100.5, 130)])

# ------------------------------------------------------------------ plans (temps de la video) : fixes pendant une idee, zoom sur les details
# (debut, position, cible, focale, transition)  transition : "g" = glissement 0.7 s, "c" = coupe nette
PLANS = [
    (0.0,  (-0.6, -3.7, 1.25), (-4.8, 0.0, 0.75), 26, "c"),     # la patrouille sur la piste
    (5.9,  (2.0, -1.6, 3.6), (-7.0, 0.0, 0.6), 22, "g"),        # Vietnam, annees 60 : la jungle vue d'en haut
    (8.5,  (0.6, -4.4, 1.5), (0.0, 0.0, -0.3), 26, "c"),     # la fosse punji
    (11.2, (0.25, -2.5, -0.25), (0.0, 0.0, -0.5), 28, "g"),  # zoom : le trou, les pieux
    (17.4, (1.6, -3.0, 1.7), (0.0, 0.0, -0.15), 26, "g"),    # un trou se voit
    (20.7, (0.8, -1.55, 1.25), (0.0, 0.0, -0.02), 30, "g"),  # zoom : treillis, feuilles, terre
    (25.4, (2.6, -3.6, 1.35), (-0.9, 0.0, 0.45), 24, "g"),   # ca ressemble a la piste ; le soldat arrive et tombe
    (31.9, (0.9, -3.3, 1.25), (-1.0, 0.0, 0.4), 26, "g"),    # le blesse, deux camarades
    (36.8, (3.4, -7.2, 3.2), (-1.2, 0.0, 0.3), 24, "g"),     # toute la patrouille bloquee
    (39.9, (-2.2, -4.6, 1.7), (-5.7, 0.0, 0.1), 24, "c"),    # d'autres pieges
    (41.5, (XP + 0.75, -1.25, 0.85), (XP, 0.0, -0.02), 30, "g"),   # zoom : planche a clous
    (45.5, (XF + 0.9, -1.9, 0.45), (XF, 0.1, 0.08), 26, "g"),      # fil-piege en travers de la piste
    (48.0, (XF + 0.55, 0.15, 0.42), (XF, 1.0, zf2 + 0.1), 36, "g"),  # zoom : la boite de conserve
    (50.3, (RX + 2.4, -2.6, 1.0), (RX, 0.0, -0.45), 26, "c"),     # ruisseau
    (52.2, (RX + 3.1, -1.9, 0.7), (RX + 3.0, 0.85, 0.15), 28, "g"),  # herbes hautes
    (53.2, (RX + 2.7, -2.0, 0.75), (RX + 0.9, 0.0, -0.3), 26, "g"),  # berge
    (56.0, (RX + 5.0, -4.6, 1.8), (RX + 1.2, 0.0, 0.0), 22, "g"),    # chaque pas est un pari
    (58.2, (2.0, -9.5, 5.0), (4.0, 0.0, -0.5), 24, "c"),     # quelque chose de plus grand
    (60.4, (9.8, -16.0, 2.4), (9.8, 0.0, -3.2), 22, "g"),   # les tunnels de Cu Chi (diorama entier)
    (64.6, (10.8, -11.5, -4.4), (10.8, 0.0, -4.7), 26, "g"), # cuisines, hopitaux, dortoirs
    (68.6, (9.4, -4.8, -0.75), (9.4, 0.4, -1.0), 24, "g"),   # combattants dessous, patrouille dessus
    (72.0, (2.6, -5.8, 1.8), (4.4, 0.2, 0.5), 24, "c"),      # les Americains s'adaptent
    (73.8, (3.5, -1.6, 0.75), (4.3, 0.2, 0.1), 30, "g"),     # zoom : sondes
    (75.7, (5.6, -3.4, -1.85), (5.6, 0.45, -2.1), 26, "c"),  # rats des tunnels
    (80.4, (6.5, -19.0, 3.2), (6.5, 0.0, -2.0), 24, "c"),    # bilan
    (86.8, (3.75, -0.8, 1.62), (4.6, 0.15, 1.58), 45, "c"),  # la peur
    (89.0, (3.2, -2.5, -1.8), (8.0, 0.45, -2.0), 26, "c"),   # le musee
]
TR = 0.7
def lis01(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def cam_v2(t):
    k = max(i for i, p in enumerate(PLANS) if p[0] <= t)
    t0, p1, v1, l1, mode = PLANS[k]
    if k and mode == "g" and t < t0 + TR:
        _, p0, v0, l0, _ = PLANS[k - 1]; u = lis01((t - t0) / TR)
        return Vector(p0).lerp(Vector(p1), u), Vector(v0).lerp(Vector(v1), u), l0 + (l1 - l0) * u
    return Vector(p1), Vector(v1), l1
rendu(s, samples=16)
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 8.0

# ------------------------------------------------------------------ vegetation genante : retiree pour toute la video (rien n'apparait / disparait)
def rayon(o):
    c = o.instance_collection
    if c is None: return 0.0
    if "r_" not in c:
        xs = [abs(v_[i]) for ob in c.all_objects if ob.type == "MESH" for v_ in ((ob.matrix_world @ Vector(b)) for b in ob.bound_box) for i in (0, 1)]
        c["r_"] = max(xs) if xs else 0.0
    return c["r_"] * o.scale.x
ECH = [i / 6.0 for i in range(int(DUREE_V2 * 6) + 1)]
CAMS = [cam_v2(t) for t in ECH]
retire = 0
for o in jungle:
    q = o.location; ra = rayon(o); bloque = False
    arbre_ = o.name.startswith(tuple(ARBRES))
    for p, v, lens in CAMS:
        if p.z > 6.0: continue                      # vue aerienne : on ne deboise pas
        d = v - p; L_ = d.length; d = d / L_; w = q - p; tq = w.dot(d)
        if w.xy.length < ra + 0.6 and q.z < p.z + 2.0: bloque = True; break
        if tq < -0.3 or tq > L_ - 0.25: continue
        if arbre_ and tq > 0.8 * L_: continue
        lat = (w - d * tq).length
        hf = math.atan(18.0 / lens) + 0.12
        if lat < math.tan(hf) * max(tq, 0.0) + 0.6 * ra + 0.25: bloque = True; break
    if not arbre_ and 0.0 < q.y < 3.2 and (abs(q.x) < 3.2 or TX0 - 1 < q.x < TX1 + 1): bloque = True   # derriere la fosse / au-dessus des tunnels
    if bloque:
        o.hide_render = True; retire += 1
print("vegetation retiree", retire, "/", len(jungle))

# ------------------------------------------------------------------ coupes : de la terre tout autour (rideau en y=0 + fond), jamais de jungle sous le sol
def rideau(nom, m, trous, xs, zs):
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); V = {}
    def v(i, j):
        if (i, j) not in V: V[(i, j)] = bm.verts.new((xs[i], 0.0, zs[j]))
        return V[(i, j)]
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if any(x0 < cx < x1 and z0 < cz < z1 for x0, x1, z0, z1 in trous): continue
            bm.faces.new((v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)))
    bm.to_mesh(me); bm.free()
    return nouveau(nom, me, m)
XS = sorted(set([-40 + 0.5 * k for k in range(161)] + [-2.0, 2.0, TX0, TX1]))
ZS = sorted(set([-30.0 + k for k in range(17)] + [-14 + 0.5 * k for k in range(25)] + [-1.8, -1.0, -0.5, Z0 - 0.03]))
ZS = [z for z in ZS if z <= Z0 - 0.03]
TROU_P = (-2.0, 2.0, -PROF, 1.0)
TROU_T = (TX0, TX1, TZ, 1.0)
rP = rideau("RideauTerreP", M["terre"], [TROU_P], XS, ZS)
rT = rideau("RideauTerreT", M["argile"], [TROU_P, TROU_T], XS, ZS)
fond_ = boite("FondTerre", -40, 40, -40, 0.0, -30.2, -30.0, M["argile"])
fenetres(rP, [CP[0]]); fenetres(rT, CT); fenetres(fond_, CP)

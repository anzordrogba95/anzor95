"""Habillage réaliste (assets Poly Haven CC0) branché sur les scènes existantes.
Activé par la variable d'environnement REALISTE=1 : commun.py appelle appliquer(commun)
avant que les scènes importent ses fonctions. Les animations et le minutage ne changent pas :
on remplace les matériaux par leur nom, le ciel par une photo HDRI, les arbres stylisés par
de vrais modèles 3D, et le rendu passe en AgX (aspect photo)."""
import bpy, math, random, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
import polyhaven as ph

HDRI = "kloofendal_48d_partly_cloudy_puresky"
ARBRES = ["island_tree_01_LOD1", "island_tree_02_LOD1", "tree_small_02_LOD1"]
BUISSONS = ["shrub_02_LOD1", "shrub_04_LOD1"]

# ------------------------------------------------------------------ outils de nœuds
def _vide(m):
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return nt.nodes, nt.links, b, out

def _jeu(N, L, id_, taille, coord=None, blend=0.25, res="2k"):
    """Jeu de textures PBR projeté en boîte (pas besoin d'UV). Retourne (couleur, rugosité, hauteur)."""
    t = ph.texture(id_, res)
    if coord is None:
        tc = N.new("ShaderNodeTexCoord"); coord = tc.outputs["Object"]
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / taille,) * 3
    L.new(coord, mp.inputs["Vector"])
    def img(chemin, non_couleur):
        n = N.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(chemin, check_existing=True)
        if non_couleur:
            n.image.colorspace_settings.name = "Non-Color"
        n.projection = "BOX"; n.projection_blend = blend
        L.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n.outputs["Color"]
    return img(t["diff"], False), img(t["rough"], True), img(t["disp"], True)

def _pbr(m, id_, taille, teinte=None, force_teinte=0.0, relief=0.35, rough_add=0.0, clair=1.0):
    N, L, b, _ = _vide(m)
    col, rough, disp = _jeu(N, L, id_, taille)
    if clair != 1.0:
        hv = N.new("ShaderNodeHueSaturation"); hv.inputs["Value"].default_value = clair
        L.new(col, hv.inputs["Color"]); col = hv.outputs[0]
    if teinte and force_teinte:
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
        mx.inputs[0].default_value = force_teinte; mx.inputs[7].default_value = (*teinte, 1)
        L.new(col, mx.inputs[6]); col = mx.outputs[2]
    L.new(col, b.inputs["Base Color"])
    if rough_add:
        ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; ad.inputs[1].default_value = rough_add; ad.use_clamp = True
        L.new(rough, ad.inputs[0]); rough = ad.outputs[0]
    L.new(rough, b.inputs["Roughness"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = relief
    L.new(disp, bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

# ------------------------------------------------------------------ matériaux réalistes
def terrain(m, herbe="leafy_grass", terre="excavated_soil_wall", t_herbe=2.0, t_terre=6.0, naturel=False):
    """Herbe photo sur le dessus, terre en coupe photo sur les faces verticales."""
    N, L, b, _ = _vide(m)
    h_col, h_r, h_d = _jeu(N, L, herbe, t_herbe)
    s_col, s_r, s_d = _jeu(N, L, terre, t_terre, blend=0.15)
    sh = N.new("ShaderNodeHueSaturation"); sh.inputs["Saturation"].default_value = 1.15
    sh.inputs["Value"].default_value = 1.05; sh.inputs["Hue"].default_value = 0.495
    L.new(s_col, sh.inputs["Color"]); s_col = sh.outputs[0]
    tc0 = N.new("ShaderNodeTexCoord")
    mac = N.new("ShaderNodeTexNoise"); mac.inputs["Scale"].default_value = 0.08; mac.inputs["Detail"].default_value = 4
    L.new(tc0.outputs["Object"], mac.inputs["Vector"])
    st0 = N.new("ShaderNodeSeparateXYZ"); L.new(tc0.outputs["Object"], st0.inputs[0])
    strat = N.new("ShaderNodeMath"); strat.operation = "MULTIPLY_ADD"; strat.inputs[1].default_value = 3.0
    L.new(mac.outputs["Fac"], strat.inputs[0]); L.new(st0.outputs["Z"], strat.inputs[2])
    sw = N.new("ShaderNodeMath"); sw.operation = "SINE"; L.new(strat.outputs[0], sw.inputs[0])
    sr = N.new("ShaderNodeMapRange"); sr.inputs["From Min"].default_value = -1; sr.inputs["To Min"].default_value = 0.75; sr.inputs["To Max"].default_value = 1.15
    L.new(sw.outputs[0], sr.inputs["Value"])
    mr2 = N.new("ShaderNodeMapRange"); mr2.inputs["To Min"].default_value = 0.7; mr2.inputs["To Max"].default_value = 1.2
    L.new(mac.outputs["Fac"], mr2.inputs["Value"])
    mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; L.new(sr.outputs[0], mm.inputs[0]); L.new(mr2.outputs[0], mm.inputs[1])
    va = N.new("ShaderNodeMix"); va.data_type = "RGBA"; va.blend_type = "MULTIPLY"; va.inputs[0].default_value = 1.0
    cm = N.new("ShaderNodeCombineColor"); [L.new(mm.outputs[0], cm.inputs[i]) for i in range(3)]
    L.new(s_col, va.inputs[6]); L.new(cm.outputs[0], va.inputs[7]); s_col = va.outputs[2]
    # herbe : on garde le détail de la photo mais on la recolore en vert vif (pelouse entretenue)
    bw = N.new("ShaderNodeRGBToBW"); L.new(h_col, bw.inputs[0])
    ct = N.new("ShaderNodeMapRange"); ct.inputs["From Min"].default_value = 0.05; ct.inputs["From Max"].default_value = 0.45
    ct.inputs["To Min"].default_value = 0.55; ct.inputs["To Max"].default_value = 1.25
    L.new(bw.outputs[0], ct.inputs["Value"])
    vert = N.new("ShaderNodeMix"); vert.data_type = "RGBA"; vert.blend_type = "MULTIPLY"; vert.inputs[0].default_value = 1.0
    vert.inputs[6].default_value = (0.13, 0.42, 0.035, 1) if not naturel else (0.15, 0.32, 0.06, 1)
    cv = N.new("ShaderNodeCombineColor"); L.new(ct.outputs[0], cv.inputs[0]); L.new(ct.outputs[0], cv.inputs[1]); L.new(ct.outputs[0], cv.inputs[2])
    L.new(cv.outputs[0], vert.inputs[7]); h_col = vert.outputs[2]
    # bandes de tonte larges
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"
    wv.inputs["Scale"].default_value = 0.08; wv.inputs["Distortion"].default_value = 0
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    st = N.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0.5
    L.new(wv.outputs["Fac"], st.inputs[0])
    tonte = N.new("ShaderNodeMix"); tonte.data_type = "RGBA"; tonte.blend_type = "MULTIPLY"
    tonte.inputs[7].default_value = (0.82, 0.88, 0.78, 1)
    mt = N.new("ShaderNodeMath"); mt.operation = "MULTIPLY"; mt.inputs[1].default_value = 0.0 if naturel else 1.0
    L.new(st.outputs[0], mt.inputs[0]); L.new(mt.outputs[0], tonte.inputs[0])
    L.new(h_col, tonte.inputs[6]); h_col = tonte.outputs[2]
    if naturel:  # taches plus seches / plus sombres a grande echelle
        mn = N.new("ShaderNodeTexNoise"); mn.inputs["Scale"].default_value = 0.03; mn.inputs["Detail"].default_value = 5
        L.new(tc.outputs["Object"], mn.inputs["Vector"])
        rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.55, 0.62, 0.35, 1)
        rp.color_ramp.elements[1].color = (1.25, 1.15, 0.8, 1)
        L.new(mn.outputs["Fac"], rp.inputs[0])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
        L.new(h_col, mx.inputs[6]); L.new(rp.outputs[0], mx.inputs[7]); h_col = mx.outputs[2]
    # masque : normale vers le haut = herbe
    geo = N.new("ShaderNodeNewGeometry"); sn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sn.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.86; mr.inputs["From Max"].default_value = 0.92
    L.new(sn.outputs["Z"], mr.inputs["Value"])
    def mix(a, c, typ="RGBA"):
        x = N.new("ShaderNodeMix"); x.data_type = typ
        L.new(mr.outputs[0], x.inputs[0])
        i = (6, 7) if typ == "RGBA" else (2, 3)
        L.new(a, x.inputs[i[0]]); L.new(c, x.inputs[i[1]])
        return x.outputs[2] if typ == "RGBA" else x.outputs[0]
    L.new(mix(s_col, h_col), b.inputs["Base Color"])
    L.new(mix(s_r, h_r, "FLOAT"), b.inputs["Roughness"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.5
    L.new(mix(s_d, h_d, "FLOAT"), bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def eau(m, teinte=(0.06, 0.55, 0.75)):
    """Eau naturelle : couleur de riviere profonde, reflets du ciel (Fresnel), vaguelettes."""
    N, L, b, out = _vide(m)
    b.inputs["Base Color"].default_value = (teinte[0] * 0.15 + 0.008, teinte[1] * 0.1 + 0.025, teinte[2] * 0.08 + 0.02, 1)
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["IOR"].default_value = 1.333
    b.inputs["Transmission Weight"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 0.6; b.inputs["Coat Roughness"].default_value = 0.01
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 0.35, 1.0)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 1.2; n1.inputs["Detail"].default_value = 8
    n1.inputs["Roughness"].default_value = 0.65
    L.new(mp.outputs[0], n1.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.45; bp.inputs["Distance"].default_value = 0.05
    L.new(n1.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    L.new(bp.outputs["Normal"], b.inputs["Coat Normal"])
    return m

def peinture(m):
    """Peinture laquée : on garde la couleur vive, on ajoute un vernis brillant et de légères irrégularités."""
    b = m.node_tree.nodes.get("Principled BSDF")
    if not b:
        return m
    b.inputs["Coat Weight"].default_value = 0.6
    b.inputs["Coat Roughness"].default_value = 0.06
    N, L = m.node_tree.nodes, m.node_tree.links
    if not b.inputs["Roughness"].is_linked:
        r = b.inputs["Roughness"].default_value
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 25
        mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = max(0, r - 0.12)
        mr.inputs["To Max"].default_value = min(1, r + 0.12)
        L.new(nz.outputs["Fac"], mr.inputs["Value"]); L.new(mr.outputs[0], b.inputs["Roughness"])
    return m

def champs(m):
    """Campagne vue d'avion : parcelles rectangulaires (verts variés, blé, terre labourée) bordées de haies,
    avec le détail d'une photo aérienne."""
    N, L, b, _ = _vide(m)
    a_col, a_r, a_d = _jeu(N, L, "aerial_grass_rock", 20)
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(12))
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = N.new("ShaderNodeTexBrick"); br.offset = 0.37; br.squash = 1.0
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 95; br.inputs["Row Height"].default_value = 55
    br.inputs["Mortar Size"].default_value = 2.2; br.inputs["Mortar Smooth"].default_value = 0.3
    br.inputs["Color1"].default_value = (0, 0, 0, 1); br.inputs["Color2"].default_value = (1, 1, 1, 1)
    br.inputs["Bias"].default_value = 0.0
    L.new(mp.outputs["Vector"], br.inputs["Vector"])
    # couleur de parcelle selon une valeur aléatoire par parcelle
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
    el = cr.color_ramp.elements
    teintes = [(0.0, (0.10, 0.38, 0.03)), (0.22, (0.20, 0.48, 0.05)), (0.42, (0.07, 0.30, 0.03)),
               (0.58, (0.62, 0.50, 0.12)), (0.70, (0.16, 0.44, 0.06)), (0.82, (0.32, 0.20, 0.09)), (0.92, (0.28, 0.52, 0.08))]
    for i, (pos, c) in enumerate(teintes):
        e = el[i] if i < 2 else el.new(pos)
        e.position = pos; e.color = (*c, 1)
    bwb = N.new("ShaderNodeRGBToBW"); L.new(br.outputs["Color"], bwb.inputs[0]); L.new(bwb.outputs[0], cr.inputs["Fac"])
    # détail photo (luminance) multiplié sur la couleur de parcelle
    bw = N.new("ShaderNodeRGBToBW"); L.new(a_col, bw.inputs[0])
    ct = N.new("ShaderNodeMapRange"); ct.inputs["From Min"].default_value = 0.05; ct.inputs["From Max"].default_value = 0.5
    ct.inputs["To Min"].default_value = 0.6; ct.inputs["To Max"].default_value = 1.3
    L.new(bw.outputs[0], ct.inputs["Value"])
    cc = N.new("ShaderNodeCombineColor"); [L.new(ct.outputs[0], cc.inputs[i]) for i in range(3)]
    mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1
    L.new(cr.outputs["Color"], mu.inputs[6]); L.new(cc.outputs[0], mu.inputs[7])
    # sillons dans les parcelles
    wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 0.6; L.new(mp.outputs["Vector"], wv.inputs["Vector"])
    wr = N.new("ShaderNodeMapRange"); wr.inputs["To Min"].default_value = 0.85; L.new(wv.outputs["Fac"], wr.inputs["Value"])
    wc = N.new("ShaderNodeCombineColor"); [L.new(wr.outputs[0], wc.inputs[i]) for i in range(3)]
    mu2 = N.new("ShaderNodeMix"); mu2.data_type = "RGBA"; mu2.blend_type = "MULTIPLY"; mu2.inputs[0].default_value = 1
    L.new(mu.outputs[2], mu2.inputs[6]); L.new(wc.outputs[0], mu2.inputs[7])
    # haies sombres entre les parcelles
    hz = N.new("ShaderNodeMix"); hz.data_type = "RGBA"; hz.inputs[7].default_value = (0.03, 0.14, 0.02, 1)
    L.new(br.outputs["Fac"], hz.inputs[0]); L.new(mu2.outputs[2], hz.inputs[6])
    L.new(hz.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4
    L.new(a_d, bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def feuillage(m, teinte=(0.12, 0.45, 0.06)):
    """Feuillage touffu : grosses touffes en relief, translucide au soleil."""
    N, L, b, _ = _vide(m)
    tc = N.new("ShaderNodeTexCoord")
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 1.6; L.new(tc.outputs["Object"], vo.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4; nz.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 0.6
    mx.inputs[6].default_value = (*teinte, 1); L.new(nz.outputs["Color"], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    b.inputs["Subsurface Weight"].default_value = 0.3; b.inputs["Subsurface Radius"].default_value = (0.4, 1.0, 0.2)
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(vo.outputs["Distance"], ad.inputs[0]); L.new(nz.outputs["Fac"], ad.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.6
    L.new(ad.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def nuage(m):
    """Nuage volumétrique : densité de bruit, bords effilochés, diffusion de la lumière."""
    N, L, b, out = _vide(m)
    N.remove(b)
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08; nz.inputs["Detail"].default_value = 6
    nz.inputs["Roughness"].default_value = 0.6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.42; mr.inputs["From Max"].default_value = 0.62
    mr.inputs["To Max"].default_value = 0.35
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    v = N.new("ShaderNodeVolumePrincipled"); v.inputs["Color"].default_value = (1, 1, 1, 1)
    v.inputs["Anisotropy"].default_value = 0.3
    L.new(mr.outputs[0], v.inputs["Density"]); L.new(v.outputs[0], out.inputs["Volume"])
    return m

REMPLACE = {
    "Terrain": terrain,
    "Pierre": lambda m: _pbr(m, "lichen_rock", 1.5, (1.0, 0.85, 0.65), 0.4, relief=0.5, clair=2.2),
    "PierreCle": lambda m: _pbr(m, "lichen_rock", 1.5, (1.0, 0.8, 0.45), 0.6, relief=0.5, clair=2.4),
    "Eau": eau, "Mer": lambda m: eau(m, (0.03, 0.35, 0.55)),
    "Bois": lambda m: _pbr(m, "bark_brown_02", 1.2, relief=0.6),
    "Tronc": lambda m: _pbr(m, "bark_brown_02", 1.2, relief=0.6),
    "Beton": lambda m: _pbr(m, "concrete_floor_02", 3.0),
    "Route": lambda m: _pbr(m, "asphalt_02", 4.0), "Piste": lambda m: _pbr(m, "asphalt_02", 4.0),
    "Champs": champs,
    "Nuage": nuage,
    "Feuilles": feuillage, "Feuilles2": lambda m: feuillage(m, (0.22, 0.5, 0.05)),
}
PEINTS = {"Blanc", "Bleu", "Rouge", "Jaune", "Orange", "AcierRouge", "Tour", "Cable", "Coque", "AileProfil",
          "Siege", "Siege2", "Sachet", "Gris"}

def materiaux():
    for m in list(bpy.data.materials):
        if m.name in REMPLACE:
            REMPLACE[m.name](m)
        elif m.name in PEINTS:
            peinture(m)

# ------------------------------------------------------------------ décor : ciel photo et vrais arbres
def ciel_hdri(force=1.0, nuages=True):
    w = bpy.data.worlds.new("CielHDRI"); bpy.context.scene.world = w; w.use_nodes = True
    N = w.node_tree.nodes; L = w.node_tree.links; bg = N["Background"]
    env = N.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(ph.hdri(HDRI), check_existing=True)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(150))
    L.new(tc.outputs["Generated"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], env.inputs["Vector"])
    # ciel un peu plus bleu et saturé
    hsv = N.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 1.25
    L.new(env.outputs["Color"], hsv.inputs["Color"]); L.new(hsv.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.1 * force
    return w

_lib = {}
_commun = None
def _collection(nom):
    """Charge (une seule fois) une collection d'un modèle Poly Haven, cachée, pour l'instancier."""
    if nom in _lib:
        return _lib[nom]
    id_ = nom.rsplit("_LOD", 1)[0]
    chemin = ph.modele(id_)
    with bpy.data.libraries.load(chemin, link=False) as (src, dst):
        dst.collections = [nom]
    c = dst.collections[0]
    pts = [o.matrix_world @ Vector(v) for o in c.all_objects if o.type == "MESH" for v in o.bound_box]
    h = max(p.z for p in pts) - min(p.z for p in pts) if pts else 1.0
    _lib[nom] = (c, h, min(p.z for p in pts) if pts else 0.0)
    return _lib[nom]

def arbre_reel(loc, m_tronc=None, m_feuilles=None, h=4.0, rond=True):
    """Remplace l'arbre stylisé par un vrai modèle 3D (instance, très légère en mémoire)."""
    petit = h < 3.5 and random.random() < 0.5
    nom = random.choice(BUISSONS if petit else ARBRES)
    c, hc, zmin = _collection(nom)
    e = bpy.data.objects.new("Arbre", None)
    e.instance_type = "COLLECTION"; e.instance_collection = c
    k = (h * (1.0 if petit else 1.7)) / hc
    e.scale = (k, k, k); e.rotation_euler = (0, 0, random.uniform(0, 2 * math.pi))
    e.location = (loc[0], loc[1], loc[2] - zmin * k)
    bpy.context.scene.collection.objects.link(e)
    # végétation autour : 1 à 2 buissons et parfois un rocher, pour un décor plus riche
    if not petit:
        for _ in range(random.randint(1, 2)):
            a = random.uniform(0, 6.3); d = random.uniform(0.25, 0.6) * h
            cb, hb, zb = _collection(random.choice(BUISSONS))
            b = bpy.data.objects.new("Buisson", None); b.instance_type = "COLLECTION"; b.instance_collection = cb
            kb = random.uniform(0.7, 1.4) / hb
            b.scale = (kb, kb, kb); b.rotation_euler = (0, 0, random.uniform(0, 6.3))
            b.location = (loc[0] + d * math.cos(a), loc[1] + d * math.sin(a), loc[2] - zb * kb)
            bpy.context.scene.collection.objects.link(b)
        if random.random() < 0.35:
            a = random.uniform(0, 6.3)
            rocher((loc[0] + 0.5 * h * math.cos(a), loc[1] + 0.5 * h * math.sin(a), loc[2]), random.uniform(0.5, 1.2))
    return e

def rocher(loc, taille=1.0):
    c, hc, zmin = _collection("boulder_01_LOD1")
    e = bpy.data.objects.new("Rocher", None); e.instance_type = "COLLECTION"; e.instance_collection = c
    k = taille / hc; e.scale = (k, k, k); e.rotation_euler = (0, 0, random.uniform(0, 6.3))
    e.location = (loc[0], loc[1], loc[2] - zmin * k - 0.15 * taille)
    bpy.context.scene.collection.objects.link(e)
    return e

def foret_reelle(ob):
    """Remplace les boules vertes (une icosphère par buisson) par de vrais arbres, même parent, même place."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    vu = set(); groupes = []
    for v in bm.verts:
        if v.index in vu:
            continue
        pile = [v]; g = []
        vu.add(v.index)
        while pile:
            x = pile.pop(); g.append(x.co.copy())
            for e in x.link_edges:
                o = e.other_vert(x)
                if o.index not in vu:
                    vu.add(o.index); pile.append(o)
        groupes.append(g)
    bm.free()
    for pts in groupes:
        n = len(pts)
        cx = sum(p.x for p in pts) / n; cy = sum(p.y for p in pts) / n
        zmin_ = min(p.z for p in pts); r = (max(p.x for p in pts) - min(p.x for p in pts)) / 2
        nom = random.choice(ARBRES)
        c, hc, zmin = _collection(nom)
        e = bpy.data.objects.new("ArbreVol", None); e.instance_type = "COLLECTION"; e.instance_collection = c
        k = (r * random.uniform(2.6, 3.4)) / hc
        e.scale = (k, k, k); e.rotation_euler = (0, 0, random.uniform(0, 6.3))
        e.parent = ob.parent
        e.location = (cx, cy, zmin_ - 1.5 - zmin * k)
        bpy.context.scene.collection.objects.link(e)
        # visibilité identique à celle de la forêt d'origine (cachée avec le sol à 44,1 s)
        _commun.visible(e, 0, 44.1)
    ob.data = bpy.data.meshes.new("ForetVide")

# ------------------------------------------------------------------ branchement
def appliquer(commun):
    global _commun
    _commun = commun
    rendu_orig = commun.rendu
    soleil_orig = commun.soleil

    def rendu(s, samples=16):
        rendu_orig(s, int(os.environ.get("ECHANTILLONS", max(samples, 20))))
        s.render.use_persistent_data = True
        materiaux()
        s.view_settings.view_transform = "AgX"
        try:
            s.view_settings.look = "AgX - Punchy"
        except TypeError:
            pass
        s.view_settings.exposure = 0.6
        ng = s.compositing_node_group
        hs = ng.nodes.new("CompositorNodeHueSat")
        out = [n for n in ng.nodes if n.bl_idname == "NodeGroupOutput"][0]
        src = out.inputs[0].links[0].from_socket
        ng.links.new(src, hs.inputs["Image"]); ng.links.new(hs.outputs["Image"], out.inputs[0])
        hs.inputs["Saturation"].default_value = 1.2
        s.cycles.max_bounces = 6; s.cycles.transmission_bounces = 6
        # feuillage net et stable d'une image a l'autre (fin du "grésillement")
        s.cycles.transparent_max_bounces = 64      # les feuilles sont des cartes transparentes empilees
        s.cycles.adaptive_threshold = 0.015
        s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        s.cycles.denoising_prefilter = "ACCURATE"
        try: s.cycles.denoising_quality = "HIGH"
        except Exception: pass
        s.cycles.seed = 0; s.cycles.use_animated_seed = False
        s.cycles.filter_width = 1.2
        larg = int(os.environ.get("LARGEUR", "810"))
        s.render.resolution_x, s.render.resolution_y = larg, int(round(larg * 16 / 9 / 2) * 2)
        # nuages allégés : pas de rebond dans le volume, pas d'échantillonnage plus grossier
        s.cycles.volume_bounces = 0; s.cycles.volume_step_rate = 4.0; s.cycles.volume_max_steps = 48
        fond = bpy.data.objects.get("FondNuage")
        if fond:  # tapis de nuages lointain : surface mate au lieu d'un volume géant
            mf = bpy.data.materials.new("NuageFond"); mf.use_nodes = True
            b = mf.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (0.92, 0.94, 0.97, 1); b.inputs["Roughness"].default_value = 1.0
            fond.data.materials.clear(); fond.data.materials.append(mf)
        foret = bpy.data.objects.get("Foret")
        if foret:
            foret_reelle(foret)
        # les collections sources des arbres ne doivent pas apparaître elles-mêmes
        for c, _, _ in _lib.values():
            if c.name in s.collection.children:
                s.collection.children.unlink(c)

    def soleil(energie=4.5, rot=(50, -30, -30), angle=3):
        # le ciel photo éclaire déjà : soleil plus doux, ombres plus naturelles
        return soleil_orig(energie * 0.7, rot, angle)

    commun.rendu = rendu
    commun.ciel_vif = ciel_hdri
    commun.arbre = arbre_reel
    commun.soleil = soleil
    commun.rocher = rocher

def instance(nom, loc, rot_z=0.0, ech=1.0, hauteur=None):
    """Instance d'un modele Poly Haven (collection du meme nom), pose au sol en loc."""
    c, hc, zmin = _collection(nom)
    e = bpy.data.objects.new(nom, None); e.instance_type = "COLLECTION"; e.instance_collection = c
    k = ech if hauteur is None else hauteur / hc
    e.scale = (k, k, k); e.rotation_euler = (0, 0, rot_z)
    e.location = (loc[0], loc[1], loc[2] - zmin * k)
    bpy.context.scene.collection.objects.link(e)
    return e

"""Outils communs aux videos 'evolution d'une invention' (Blender / bpy).
Couleurs vives, ciel bleu, animations par images cles, rendu Cycles vertical 576x1024."""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix

FPS = 24
# insertion d'une sequence : tout instant >= DECALE[0] (temps du script) est decale de DECALE[1] s
DECALE = [None, 0.0]
_REEL = [False]
class temps_reel:
    """Dans ce bloc, les instants donnes sont des temps video reels (pas de decalage)."""
    def __enter__(self): _REEL[0] = True
    def __exit__(self, *a): _REEL[0] = False
def f(t):
    if DECALE[0] is not None and not _REEL[0] and t >= DECALE[0] - 1e-9:
        t += DECALE[1]
    return int(round(t * FPS)) + 1

def init(duree, graine=3):
    random.seed(graine)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = FPS
    s.frame_start, s.frame_end = 1, f(duree)
    return s

def col():
    return bpy.context.collection

# ------------------------------------------------------------------ animation
def _fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out

def cle(ob, attr, t, valeur, interp=None, easing=None):
    setattr(ob, attr, valeur)
    ob.keyframe_insert(attr, frame=f(t))
    if interp or easing:
        for fc in _fcurves(ob):
            if fc.data_path != attr:
                continue
            for k in fc.keyframe_points:
                if int(round(k.co.x)) == f(t):
                    if interp:
                        k.interpolation = interp
                    if easing:
                        k.easing = easing

def visible(ob, t_on, t_off=None):
    """Visible au rendu de t_on a t_off (secondes)."""
    for o in [ob] + list(ob.children_recursive):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False; o.keyframe_insert("hide_render", frame=max(1, f(t_on)))
        if t_off is not None:
            o.hide_render = True; o.keyframe_insert("hide_render", frame=f(t_off))
        for fc in _fcurves(o):
            if fc.data_path == "hide_render":
                for k in fc.keyframe_points:
                    k.interpolation = "CONSTANT"

def pop(ob, t0, duree=0.35, echelle=(1, 1, 1), t_fin=None):
    """Apparition avec petit rebond (scale 0 -> echelle), et disparition optionnelle."""
    e = Vector(echelle)
    cle(ob, "scale", 0, (0, 0, 0)); cle(ob, "scale", max(0.0, t0 - 0.001), (0, 0, 0))
    cle(ob, "scale", t0 + duree, e, "BACK", "EASE_OUT")
    if t_fin is not None:
        cle(ob, "scale", t_fin, e); cle(ob, "scale", t_fin + 0.25, (0, 0, 0))

def cle_valeur(mat, noeud, t, v):
    n = mat.node_tree.nodes[noeud]
    n.outputs[0].default_value = v
    n.outputs[0].keyframe_insert("default_value", frame=f(t))

# ------------------------------------------------------------------ geometrie
def nouveau(nom, me, m=None, parent=None):
    ob = bpy.data.objects.new(nom, me); col().objects.link(ob)
    if m is not None:
        ob.data.materials.append(m)
    if parent is not None:
        ob.parent = parent
    return ob

def vide(nom, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(nom, None); col().objects.link(ob)
    ob.location = loc
    if parent is not None:
        ob.parent = parent
    return ob

def lisse(ob, angle=None):
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob

def boite(nom, x0, x1, y0, y1, z0, z1, m=None, origine=None, parent=None):
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent)
    if origine is not None:
        o = Vector(origine)
        for v in me.vertices:
            v.co -= o
        ob.location = o
    return ob

def prisme(nom, poly, y0, y1, m=None, origine=None, parent=None):
    """Polygone dans le plan XZ extrude de y0 a y1."""
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    av = [bm.verts.new((x, y0, z)) for x, z in poly]
    ar = [bm.verts.new((x, y1, z)) for x, z in poly]
    bm.faces.new(av); bm.faces.new(list(reversed(ar)))
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        bm.faces.new([av[i], av[j], ar[j], ar[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent)
    if origine is not None:
        o = Vector(origine)
        for v in me.vertices:
            v.co -= o
        ob.location = o
    return ob

def barre_bm(bm, p0, p1, r, segs=8, r1=None):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    if d.length < 1e-5:
        return
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r1 is None else r1,
                          depth=d.length, matrix=Matrix.Translation((p0 + p1) / 2) @ rot)

def barres(nom, segments, r, m, segs=8, origine=None, parent=None):
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    o = Vector(origine) if origine is not None else Vector()
    for a, b in segments:
        barre_bm(bm, Vector(a) - o, Vector(b) - o, r, segs)
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent); lisse(ob)
    if origine is not None:
        ob.location = o
    return ob

def sphere(nom, loc, r, m, subdiv=3, parent=None):
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent); ob.location = loc; lisse(ob)
    return ob

def cylindre(nom, loc, r, h, m, verts=24, axe="Z", parent=None, r_haut=None):
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r,
                          radius2=r if r_haut is None else r_haut, depth=h)
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent); ob.location = loc
    if axe == "X":
        ob.rotation_euler = (0, math.pi / 2, 0)
    elif axe == "Y":
        ob.rotation_euler = (math.pi / 2, 0, 0)
    lisse(ob)
    return ob

def courbe(nom, pts, epaisseur, m, parent=None, resolution=12):
    cu = bpy.data.curves.new(nom, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = epaisseur; cu.bevel_resolution = 3; cu.resolution_u = resolution
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    return nouveau(nom, cu, m, parent)

def fleche(nom, m, longueur=1.0, r=0.07, parent=None):
    """Fleche pointant vers +Z, base a l'origine."""
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    barre_bm(bm, (0, 0, 0), (0, 0, longueur * 0.62), r, 16)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r * 2.6, radius2=0.0,
                          depth=longueur * 0.38, matrix=Matrix.Translation((0, 0, longueur * 0.81)))
    bm.to_mesh(me); bm.free()
    ob = nouveau(nom, me, m, parent); lisse(ob)
    ob.rotation_mode = "QUATERNION"
    return ob

def orienter(ob, direction):
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector(direction).to_track_quat("Z", "Y")

# ------------------------------------------------------------------ materiaux
def _principled(nom):
    m = bpy.data.materials.new(nom); m.use_nodes = True
    nt = m.node_tree
    return m, nt.nodes, nt.links, nt.nodes["Principled BSDF"]

def mat(nom, rgb, rough=0.55, metal=0.0, emission=0.0, bruit=0.0, echelle=10.0, alpha=1.0):
    m, N, L, b = _principled(nom)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emission:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emission
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    if bruit:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = echelle
        nz.inputs["Detail"].default_value = 5
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
        mx.inputs[0].default_value = bruit; mx.inputs[6].default_value = (*rgb, 1)
        L.new(nz.outputs["Color"], mx.inputs[7]); L.new(mx.outputs[2], b.inputs["Base Color"])
    return m

def mat_emission(nom, rgb, force=3.0):
    m = bpy.data.materials.new(nom); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    N.remove(N["Principled BSDF"])
    e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (*rgb, 1); e.inputs[1].default_value = force
    L.new(e.outputs[0], N["Material Output"].inputs["Surface"])
    return m

def mat_eau(nom="Eau", rgb=(0.0, 0.42, 0.75), transparence=0.35):
    m, N, L, b = _principled(nom)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = 0.05
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.2
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15
    L.new(nz.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (0.6, 0.9, 1, 1)
    ms = N.new("ShaderNodeMixShader"); ms.inputs[0].default_value = 1 - transparence
    L.new(tr.outputs[0], ms.inputs[1]); L.new(b.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], N["Material Output"].inputs["Surface"])
    return m

def mat_terrain(nom="Terrain", herbe=(0.12, 0.50, 0.03), herbe2=(0.22, 0.62, 0.05),
                couches=((0.62, 0.30, 0.09), (0.45, 0.19, 0.05), (0.75, 0.42, 0.15), (0.35, 0.14, 0.04)),
                echelle_couches=0.35):
    """Herbe sur les faces horizontales, couches de terre colorees sur les faces de coupe."""
    m, N, L, b = _principled(nom)
    b.inputs["Roughness"].default_value = 0.9
    tc = N.new("ShaderNodeTexCoord"); geo = N.new("ShaderNodeNewGeometry")
    # couches de terre : bandes selon Z deformees par du bruit
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.25; nz.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mz = N.new("ShaderNodeMath"); mz.operation = "MULTIPLY_ADD"
    mz.inputs[1].default_value = 2.0
    L.new(nz.outputs["Fac"], mz.inputs[0]); L.new(sep.outputs["Z"], mz.inputs[2])
    sc = N.new("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = echelle_couches
    L.new(mz.outputs[0], sc.inputs[0])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L.new(sc.outputs[0], fr.inputs[0])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    el = rp.color_ramp.elements
    for i, c in enumerate(couches):
        e = el[i] if i < 2 else el.new(0)
        e.position = i / len(couches); e.color = (*c, 1)
    L.new(fr.outputs[0], rp.inputs["Fac"])
    grain = N.new("ShaderNodeTexNoise"); grain.inputs["Scale"].default_value = 6; grain.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], grain.inputs["Vector"])
    terre = N.new("ShaderNodeMix"); terre.data_type = "RGBA"; terre.blend_type = "MULTIPLY"
    terre.inputs[0].default_value = 0.45
    L.new(rp.outputs["Color"], terre.inputs[6]); L.new(grain.outputs["Color"], terre.inputs[7])
    # herbe : bandes de tonte legeres + bruit
    hn = N.new("ShaderNodeTexNoise"); hn.inputs["Scale"].default_value = 0.5
    L.new(tc.outputs["Object"], hn.inputs["Vector"])
    hm = N.new("ShaderNodeMix"); hm.data_type = "RGBA"
    hm.inputs[6].default_value = (*herbe, 1); hm.inputs[7].default_value = (*herbe2, 1)
    L.new(hn.outputs["Fac"], hm.inputs[0])
    # masque herbe = normale vers le haut
    sn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sn.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.55; mr.inputs["From Max"].default_value = 0.75
    L.new(sn.outputs["Z"], mr.inputs["Value"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(mr.outputs[0], mix.inputs[0]); L.new(terre.outputs[2], mix.inputs[6]); L.new(hm.outputs[2], mix.inputs[7])
    L.new(mix.outputs[2], b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    L.new(grain.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def mat_pierre(nom="Pierre", rgb=(0.78, 0.66, 0.48)):
    m, N, L, b = _principled(nom)
    b.inputs["Roughness"].default_value = 0.85
    tc = N.new("ShaderNodeTexCoord")
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 3
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 8
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 0.35
    mx.inputs[6].default_value = (*rgb, 1)
    L.new(nz.outputs["Color"], mx.inputs[7]); L.new(mx.outputs[2], b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4
    L.new(vo.outputs["Distance"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

# ------------------------------------------------------------------ decor
def ciel_vif(force=1.0, nuages=True):
    w = bpy.data.worlds.new("Ciel"); bpy.context.scene.world = w; w.use_nodes = True
    N = w.node_tree.nodes; L = w.node_tree.links; bg = N["Background"]
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    rp = N.new("ShaderNodeValToRGB"); e = rp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.62, 0.82, 1.0, 1)
    e[1].position = 0.45; e[1].color = (0.06, 0.32, 0.95, 1)
    L.new(sep.outputs["Z"], rp.inputs["Fac"])
    sortie = rp.outputs["Color"]
    if nuages:
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 4)
        L.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5
        nz.inputs["Detail"].default_value = 6; nz.inputs["Roughness"].default_value = 0.55
        L.new(mp.outputs["Vector"], nz.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.55
        cr.color_ramp.elements[1].position = 0.72
        L.new(nz.outputs["Fac"], cr.inputs["Fac"])
        hz = N.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = 0.02; hz.inputs["From Max"].default_value = 0.2
        L.new(sep.outputs["Z"], hz.inputs["Value"])
        mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
        L.new(cr.outputs["Color"], mu.inputs[0]); L.new(hz.outputs[0], mu.inputs[1])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = (1, 1, 1, 1)
        L.new(mu.outputs[0], mx.inputs[0]); L.new(sortie, mx.inputs[6]); sortie = mx.outputs[2]
    L.new(sortie, bg.inputs["Color"]); bg.inputs["Strength"].default_value = force
    return w

def soleil(energie=4.5, rot=(50, -30, -30), angle=3):
    l = bpy.data.lights.new("Soleil", "SUN"); l.energy = energie; l.angle = math.radians(angle)
    l.color = (1.0, 0.97, 0.9)
    o = bpy.data.objects.new("Soleil", l); col().objects.link(o)
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    return o

def arbre(loc, m_tronc, m_feuilles, h=4.0, rond=True):
    x, y, z = loc
    t = cylindre("Tronc", (x, y, z + h * 0.25), h * 0.06, h * 0.5, m_tronc, 8)
    if rond:
        for dx, dy, dz, r in ((0, 0, 0.65, 0.33), (0.18, 0.1, 0.55, 0.24), (-0.15, -0.1, 0.58, 0.25), (0, 0.05, 0.8, 0.22)):
            sphere("Feuilles", (x + dx * h, y + dy * h, z + dz * h), r * h, m_feuilles, 2)
    else:
        cylindre("Sapin", (x, y, z + h * 0.62), h * 0.28, h * 0.8, m_feuilles, 10, r_haut=0.0)
    return t

def camera(lens=26):
    cd = bpy.data.cameras.new("Camera"); cd.lens = lens; cd.clip_end = 5000
    cam = bpy.data.objects.new("Camera", cd); col().objects.link(cam)
    cible = bpy.data.objects.new("CibleCam", None); col().objects.link(cible)
    tr = cam.constraints.new("TRACK_TO"); tr.target = cible
    tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    return cam, cible

def plan(cam, cible, t, pos, vise, coupe=False, lens=None):
    """Position de camera a l'instant t. coupe=True : changement de plan net."""
    cle(cam, "location", t, pos)
    cle(cible, "location", t, vise)
    if coupe:  # la cle precedente devient constante : saut net a l'instant t
        for ob in (cam, cible):
            for fc in _fcurves(ob):
                if fc.data_path != "location":
                    continue
                avant = [k for k in fc.keyframe_points if k.co.x < f(t) - 0.5]
                if avant:
                    max(avant, key=lambda k: k.co.x).interpolation = "CONSTANT"
    if lens is not None:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f(t))

def rendu(s, samples=12):
    r = s.render
    r.engine = "CYCLES"; s.cycles.device = "CPU"
    s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = 0.05
    s.cycles.max_bounces = 4; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 2
    s.cycles.transmission_bounces = 4; s.cycles.transparent_max_bounces = 8
    r.resolution_x, r.resolution_y = 576, 1024
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0.0
    # flou de mouvement (obturateur qui s'ouvre a l'image : pas de trainee sur les coupes)
    r.use_motion_blur = True; r.motion_blur_shutter = 0.5; r.motion_blur_position = "START"
    # halo lumineux (bloom) sur les elements emissifs
    ng = bpy.data.node_groups.new("Compo", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers"); gl = ng.nodes.new("CompositorNodeGlare")
    out = ng.nodes.new("NodeGroupOutput")
    gl.inputs["Type"].default_value = "Bloom"
    gl.inputs["Threshold"].default_value = 1.0
    gl.inputs["Strength"].default_value = 0.35
    gl.inputs["Size"].default_value = 0.5
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"]); ng.links.new(gl.outputs["Image"], out.inputs[0])
    s.compositing_node_group = ng; r.use_compositing = True

def lancer(s, dossier_defaut, blend=None):
    args = sys.argv[1:]
    out = args[args.index("--out") + 1] if "--out" in args else dossier_defaut
    os.makedirs(out, exist_ok=True)
    if "--save" in args and blend:
        bpy.ops.wm.save_as_mainfile(filepath=blend)
    if "--test" in args:
        for t in map(float, args[args.index("--test") + 1].split(",")):
            fr = int(round(t * FPS)) + 1; s.frame_set(fr)
            s.render.filepath = os.path.join(out, f"test_{t:05.1f}s.png")
            bpy.ops.render.render(write_still=True)
    elif "--range" in args:
        a, b = args[args.index("--range") + 1].split(":")
        s.frame_start, s.frame_end = int(a), int(b)
        s.render.filepath = os.path.join(out, "f_")
        bpy.ops.render.render(animation=True)

# ------------------------------------------------------------------ habillage réaliste optionnel (REALISTE=1)
if os.environ.get("REALISTE") == "1":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import realiste
    realiste.appliquer(sys.modules[__name__])

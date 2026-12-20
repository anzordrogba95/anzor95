"""Fusil type M16 procedural (silhouette historique, noir mat) + placement entre les mains d'un rig MakeHuman.
Repere local : +X = vers la bouche du canon, +Z = haut, origine = haut de la poignee pistolet."""
import bpy, bmesh, math
from mathutils import Vector, Matrix

def _mat(nom, rgb, rough, metal=0.0):
    m = bpy.data.materials.get(nom)
    if m: return m
    m = bpy.data.materials.new(nom); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m

def _boite(bm, x0, x1, z0, z1, l, x0b=None, z0b=None, z1b=None):
    """boite (eventuellement effilee : a x0, z va de z0b a z1b)"""
    za0 = z0 if z0b is None else z0b; za1 = z1 if z1b is None else z1b
    w = l / 2
    vs = [bm.verts.new(p) for p in ((x0, -w, za0), (x1, -w, z0), (x1, w, z0), (x0, w, za0),
                                     (x0, -w, za1), (x1, -w, z1), (x1, w, z1), (x0, w, za1))]
    for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([vs[i] for i in f])

def _cyl(bm, x0, x1, z, r, n=14):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=x1 - x0,
                                matrix=Matrix.Translation(((x0 + x1) / 2, 0, z)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    return res

def m16(nom="M16"):
    bm = bmesh.new()
    _boite(bm, -0.06, 0.20, 0.0, 0.07, 0.032)                 # carcasse
    _boite(bm, 0.0, 0.17, 0.07, 0.085, 0.014)                 # base poignee de transport
    _boite(bm, 0.02, 0.16, 0.085, 0.105, 0.016)               # poignee de transport
    _boite(bm, -0.30, -0.06, -0.01, 0.06, 0.036, z0b=-0.075, z1b=0.06)   # crosse
    _boite(bm, -0.31, -0.30, -0.075, 0.06, 0.04)              # plaque de couche
    # poignee pistolet inclinee
    g = bmesh.new(); _boite(g, -0.018, 0.018, -0.11, 0.0, 0.028)
    bmesh.ops.rotate(g, verts=g.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-22), 3, "Y"))
    me_g = bpy.data.meshes.new("tmp"); g.to_mesh(me_g); g.free(); bm.from_mesh(me_g); bpy.data.meshes.remove(me_g)
    _boite(bm, 0.055, 0.095, -0.16, 0.0, 0.024, x0b=None)     # chargeur
    _boite(bm, -0.02, 0.05, -0.035, -0.0, 0.006)              # pontet
    _cyl(bm, 0.20, 0.40, 0.035, 0.027, 16)                    # garde-main
    _cyl(bm, 0.18, 0.21, 0.035, 0.031, 16)                    # anneau
    _cyl(bm, 0.40, 0.58, 0.035, 0.008)                        # canon
    _cyl(bm, 0.58, 0.62, 0.035, 0.011)                        # cache-flamme
    _boite(bm, 0.43, 0.45, 0.035, 0.10, 0.012, z1b=0.085)     # guidon
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    o = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(_mat("fusil_noir", (0.018, 0.018, 0.017), 0.55, 0.15))
    mod = o.modifiers.new("b", "BEVEL"); mod.width = 0.0025; mod.segments = 2
    return o

def placer(o, rig, decal=(0.0, 0.0, 0.0)):
    """aligne le fusil : poignee dans la main droite, canon vers la main gauche."""
    bpy.context.view_layer.update()
    W = rig.matrix_world; P = rig.pose.bones
    md = W @ P["wrist.R"].tail; mg = W @ P["wrist.L"].tail
    x = (mg - md).normalized()
    haut = Vector((0, 0, 1))
    y = haut.cross(x).normalized(); z = x.cross(y).normalized()
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = md + z * (-0.01) + x * 0.0 + Vector(decal)
    o.matrix_world = m

def cle(o, fr):
    o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_euler", frame=fr)

# ------------------------------------------------------------------ prise realiste : crosse a l'epaule, bras en IK vers l'arme
def _ik(poseur, cote, cible, pole):
    """bras 2 segments : l'epaule vise de facon que la tete du poignet arrive sur 'cible' (monde)."""
    rig = poseur.rig; P = poseur.P; W = rig.matrix_world; Winv = W.to_3x3().inverted()
    bpy.context.view_layer.update()
    S = W @ P["upperarm01.%s" % cote].head
    L1 = ((W @ P["upperarm02.%s" % cote].tail) - S).length
    L2 = ((W @ P["lowerarm02.%s" % cote].tail) - (W @ P["lowerarm01.%s" % cote].head)).length
    t = cible - S; D = min(t.length, (L1 + L2) * 0.995); u = t.normalized()
    a = math.acos(max(-1, min(1, (L1 * L1 + D * D - L2 * L2) / (2 * L1 * D))))
    p = (pole - u * pole.dot(u)).normalized()
    haut = u * math.cos(a) + p * math.sin(a)
    for o in ("upperarm01", "upperarm02"): poseur.viser("%s.%s" % (o, cote), (Winv @ haut).normalized())
    bpy.context.view_layer.update()
    coude = W @ P["lowerarm01.%s" % cote].head
    bas = (cible - coude).normalized()
    for o in ("lowerarm01", "lowerarm02"): poseur.viser("%s.%s" % (o, cote), (Winv @ bas).normalized())

def tenir(o, poseur, plongee=22, vers_gauche=0.12):
    """place le fusil crosse dans le creux de l'epaule droite, canon vers l'avant et un peu vers le bas,
    puis amene la main droite sur la poignee et la gauche sous le garde-main."""
    rig = poseur.rig; P = poseur.P
    bpy.context.view_layer.update()
    W = rig.matrix_world; R3 = W.to_3x3().normalized()
    av = (R3 @ Vector((0, -1, 0))).normalized(); ga = (R3 @ Vector((1, 0, 0))).normalized(); hz = Vector((0, 0, 1))
    epaule = W @ P["upperarm01.R"].head
    crosse = epaule + av * 0.05 + ga * 0.06 - hz * 0.04
    a = math.radians(plongee)
    x = (av * math.cos(a) + ga * vers_gauche - hz * math.sin(a)).normalized()
    y = hz.cross(x).normalized(); z = x.cross(y).normalized()
    org = crosse + x * 0.31
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = org
    o.matrix_world = m
    # mains (repere fusil -> monde)
    grip = org + x * (-0.03) + z * (-0.07)
    poignet_d = grip - x * 0.05 + z * 0.045 - y * 0.015
    garde = org + x * 0.29 + z * 0.0
    poignet_g = garde - z * 0.045 - x * 0.06 + y * 0.02
    _ik(poseur, "R", poignet_d, -hz + (-ga) * 0.9 - av * 0.2)
    _ik(poseur, "L", poignet_g, -hz * 1.0 + ga * 0.25)
    Winv = W.to_3x3().inverted()
    poseur.viser("wrist.R", (Winv @ (x * 0.75 - z * 0.65)).normalized())
    poseur.viser("wrist.L", (Winv @ (x * 0.9 - y * 0.2 + z * 0.2)).normalized())
    bpy.context.view_layer.update()

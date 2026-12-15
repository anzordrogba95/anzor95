"""Decor de rue de ville (style europeen debut XXe) : chaussee, trottoirs, rangees d'immeubles avec fenetres,
corniches, devantures, lampadaires. Rue le long de X ; facades face a la rue en y = +/- Y_FACADE."""
import bpy, bmesh, math, random, os
from mathutils import Vector
from commun import col, mat, mat_emission, nouveau, boite, lisse

def _bm_boite(bm, x0, x1, y0, y1, z0, z1):
    r = bmesh.ops.create_cube(bm, size=1)
    for v in r["verts"]:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1

class Lot:
    """Accumule des boites par materiau, puis cree un objet par materiau."""
    def __init__(self):
        self.bms = {}
    def boite(self, m, *b):
        if m.name not in self.bms:
            self.bms[m.name] = (m, bmesh.new())
        _bm_boite(self.bms[m.name][1], *b)
    def creer(self, nom):
        obs = []
        for _, (m, bm) in self.bms.items():
            me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
            obs.append(nouveau(nom + "_" + m.name, me, m))
        return obs

def materiaux():
    M = dict(
        paves=mat("Paves", (0.45, 0.42, 0.4), 0.8), trottoir=mat("Trottoir", (0.62, 0.6, 0.57), 0.8),
        bordure=mat("Bordure", (0.7, 0.69, 0.66), 0.7), route=mat("Route", (0.12, 0.12, 0.13), 0.8),
        ligne=mat("Marquage", (0.95, 0.95, 0.9), 0.6),
        murs=[mat("Brique", (0.55, 0.25, 0.18), 0.8), mat("Crepi", (0.85, 0.78, 0.62), 0.85),
              mat("CrepiGris", (0.75, 0.75, 0.73), 0.85), mat("BriqueRouge2", (0.6, 0.3, 0.2), 0.8),
              mat("CrepiOcre", (0.86, 0.62, 0.38), 0.85), mat("CrepiBleu", (0.55, 0.66, 0.75), 0.85)],
        pierre=mat("PierreTaille", (0.88, 0.85, 0.78), 0.7), vitre=mat("VitreImm", (0.04, 0.06, 0.08), 0.06, metal=0.6),
        vitre_nuit=mat_emission("VitreNuit", (1.0, 0.7, 0.35), 0.0),
        volet=mat("Volet", (0.12, 0.3, 0.2), 0.6), toit=mat("ToitZinc", (0.28, 0.3, 0.33), 0.5, metal=0.6),
        stores=[mat("Store1", (0.75, 0.08, 0.06), 0.8), mat("Store2", (0.05, 0.35, 0.2), 0.8), mat("Store3", (0.9, 0.7, 0.1), 0.8)],
        devanture=mat("Devanture", (0.08, 0.1, 0.12), 0.4),
    )
    return M

def textures_reelles():
    """A appeler quand REALISTE=1 : vraies textures Poly Haven pour les materiaux de la ville."""
    import realiste as RE
    RE.REMPLACE.update({
        "Paves": lambda m: RE._pbr(m, "cobblestone_floor_04", 2.0, relief=0.6),
        "Trottoir": lambda m: RE._pbr(m, "concrete_pavement_02", 2.0, relief=0.4),
        "Brique": lambda m: RE._pbr(m, "red_brick_03", 2.0, relief=0.5),
        "BriqueRouge2": lambda m: RE._pbr(m, "castle_brick_02_red", 2.5, relief=0.5),
        "Crepi": lambda m: RE._pbr(m, "beige_wall_001", 3.0, relief=0.3),
        "CrepiGris": lambda m: RE._pbr(m, "grey_plaster", 3.0, relief=0.3),
        "CrepiOcre": lambda m: RE._pbr(m, "beige_wall_001", 3.0, (1.0, 0.7, 0.45), 0.6, relief=0.3),
        "CrepiBleu": lambda m: RE._pbr(m, "grey_plaster", 3.0, (0.65, 0.8, 1.0), 0.5, relief=0.3),
    })

def immeuble(L, M, x0, x1, cote, y_fac, prof, etages, m_mur, rng, nuit):
    """Un immeuble de x0 a x1 ; facade en y = cote*y_fac, qui s'etend vers l'exterieur (cote*(y_fac+prof))."""
    ya, yb = sorted((cote * y_fac, cote * (y_fac + prof)))
    H_RDC, H_ET = 4.2, 3.3
    h = H_RDC + etages * H_ET
    L.boite(m_mur, x0, x1, ya, yb, 0, h)
    f = cote * y_fac   # plan de facade
    def saillie(e):  # boite collee a la facade, epaisseur e vers la rue
        return (f - e, f) if cote > 0 else (f, f + e)
    # corniche + toit
    y0, y1 = saillie(0.35); L.boite(M["pierre"], x0 - 0.1, x1 + 0.1, y0, y1, h - 0.35, h)
    L.boite(M["toit"], x0, x1, ya, yb, h, h + 0.25)
    # bandeau au-dessus du rez-de-chaussee
    y0, y1 = saillie(0.2); L.boite(M["pierre"], x0, x1, y0, y1, H_RDC - 0.25, H_RDC)
    # fenetres des etages
    larg = x1 - x0; n = max(2, int(larg / 2.4)); pas = larg / n
    for e in range(etages):
        z0 = H_RDC + e * H_ET + 0.9; z1 = z0 + 1.75
        for k in range(n):
            xc = x0 + pas * (k + 0.5); wx = 0.62
            m_v = M["vitre_nuit"] if nuit and rng.random() < 0.35 else M["vitre"]
            y0, y1 = saillie(0.02); L.boite(m_v, xc - wx, xc + wx, y0, y1, z0, z1)
            y0, y1 = saillie(0.08)
            L.boite(M["pierre"], xc - wx - 0.12, xc + wx + 0.12, y0, y1, z1, z1 + 0.14)       # linteau
            L.boite(M["pierre"], xc - wx - 0.1, xc + wx + 0.1, y0, y1, z0 - 0.14, z0)         # appui
            L.boite(M["pierre"], xc - wx - 0.1, xc - wx, y0, y1, z0, z1)
            L.boite(M["pierre"], xc + wx, xc + wx + 0.1, y0, y1, z0, z1)
            L.boite(M["pierre"], xc - 0.03, xc + 0.03, y0, y1, z0, z1)                      # meneau
            L.boite(M["pierre"], xc - wx, xc + wx, y0, y1, z0 + 1.1, z0 + 1.15)
            if rng.random() < 0.5:   # volets ouverts
                y0, y1 = saillie(0.05)
                L.boite(M["volet"], xc - wx - 0.72, xc - wx - 0.12, y0, y1, z0, z1)
                L.boite(M["volet"], xc + wx + 0.12, xc + wx + 0.72, y0, y1, z0, z1)
    # rez-de-chaussee : devantures + stores
    nb = max(1, int(larg / 5.0)); pas = larg / nb
    st = rng.choice(M["stores"])
    for k in range(nb):
        xa = x0 + pas * k + 0.5; xb = x0 + pas * (k + 1) - 0.5
        y0, y1 = saillie(0.03); L.boite(M["vitre_nuit"] if nuit and rng.random() < 0.6 else M["devanture"], xa, xb, y0, y1, 0.4, 3.3)
        y0, y1 = saillie(0.12); L.boite(M["pierre"], xa - 0.15, xb + 0.15, y0, y1, 3.3, 3.55)
        L.boite(M["pierre"], xa - 0.15, xb + 0.15, y0, y1, 0.0, 0.4)
        if rng.random() < 0.7:
            y0, y1 = saillie(1.3); L.boite(st, xa - 0.1, xb + 0.1, y0, y1, 3.45, 3.6)
    return h

def rue(x0=-60.0, x1=420.0, demi_chaussee=4.0, larg_trottoir=4.5, graine=4, x_asphalte=None, nuit=True):
    """Construit la rue entiere. Retourne (M, objets_vitres_nuit_materiau)."""
    rng = random.Random(graine)
    M = materiaux()
    xa = x_asphalte if x_asphalte is not None else x1
    boite("Chaussee", x0 - 50, xa, -demi_chaussee, demi_chaussee, -0.3, 0.0, M["paves"])
    if xa < x1:
        boite("Asphalte", xa, x1 + 200, -demi_chaussee, demi_chaussee, -0.3, 0.003, M["route"])
        for k in range(int((x1 + 200 - xa) / 9)):
            x = xa + 4 + k * 9
            boite("Marquage", x, x + 4.5, -0.07, 0.07, 0.0, 0.007, M["ligne"])
    y_fac = demi_chaussee + larg_trottoir
    for c in (-1, 1):
        ya, yb = sorted((c * demi_chaussee, c * y_fac))
        boite("Trottoir", x0 - 50, x1 + 200, ya, yb, -0.3, 0.15, M["trottoir"])
        yb0, yb1 = sorted((c * demi_chaussee, c * (demi_chaussee + 0.25)))
        boite("Bordure", x0 - 50, x1 + 200, yb0, yb1, -0.3, 0.16, M["bordure"])
    L = Lot()
    for c in (-1, 1):
        x = x0 - 50
        while x < x1 + 200:
            larg = rng.uniform(9, 15)
            immeuble(L, M, x, x + larg, c, y_fac, rng.uniform(10, 14), rng.randint(3, 5), rng.choice(M["murs"]), rng, nuit)
            x += larg
    L.creer("Ville")
    return M, y_fac

def mobilier(y_fac, x0=-60.0, x1=420.0, pas=16.0, demi_chaussee=4.0):
    """Lampadaires (Poly Haven) le long des trottoirs."""
    import realiste as RE
    for c in (-1, 1):
        k = 0
        x = x0 + (0 if c > 0 else pas / 2)
        while x < x1:
            RE.instance("street_lamp_01", (x, c * (demi_chaussee + 0.7), 0.15), rot_z=math.pi / 2 * (1 if c > 0 else -1), ech=1.0)
            x += pas; k += 1

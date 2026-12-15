"""Téléchargement d'assets Poly Haven (CC0) dans /home/user/assets/polyhaven.
python3 polyhaven.py texture ID [2k]      -> diff / nor_gl / rough / disp en jpg
python3 polyhaven.py hdri ID [2k]         -> .hdr
python3 polyhaven.py modele ID [1k]       -> .blend + ses textures
Utilisable aussi depuis Python : from polyhaven import texture, hdri, modele"""
import json, os, sys, time, urllib.request

RACINE = "/home/user/assets/polyhaven"
API = "https://api.polyhaven.com"
UA = {"User-Agent": "video-pipeline/1.0"}

def _get(url, dest=None):
    for essai in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            if dest:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                open(dest, "wb").write(data)
            return data
        except Exception as e:
            if essai == 3:
                raise
            time.sleep(2 * (essai + 1))

def _infos(id_):
    return json.loads(_get(f"{API}/files/{id_}"))

def _credit(id_, type_):
    os.makedirs(RACINE, exist_ok=True)
    f = os.path.join(RACINE, "CREDITS.txt")
    ligne = f"{type_} {id_} - Poly Haven (https://polyhaven.com/a/{id_}) - CC0\n"
    if not os.path.exists(f) or ligne not in open(f).read():
        open(f, "a").write(ligne)

def texture(id_, res="2k"):
    """Retourne {diff, nor, rough, disp} -> chemins locaux."""
    d = os.path.join(RACINE, "textures", id_)
    cartes = {"diff": "Diffuse", "nor": "nor_gl", "rough": "Rough", "disp": "Displacement"}
    out = {}
    infos = None
    for k, cle in cartes.items():
        chemin = os.path.join(d, f"{id_}_{k}_{res}.jpg")
        if not os.path.exists(chemin):
            infos = infos or _infos(id_)
            if cle not in infos:
                continue
            _get(infos[cle][res]["jpg"]["url"], chemin)
        out[k] = chemin
    _credit(id_, "texture")
    return out

def hdri(id_, res="2k"):
    chemin = os.path.join(RACINE, "hdri", f"{id_}_{res}.hdr")
    if not os.path.exists(chemin):
        _get(_infos(id_)["hdri"][res]["hdr"]["url"], chemin)
    _credit(id_, "hdri")
    return chemin

def modele(id_, res="1k"):
    d = os.path.join(RACINE, "modeles", id_)
    b = _infos(id_)["blend"][res]["blend"] if not os.path.exists(os.path.join(d, f"{id_}_{res}.blend")) else None
    chemin = os.path.join(d, f"{id_}_{res}.blend")
    if b:
        _get(b["url"], chemin)
        for rel, inc in b.get("include", {}).items():
            dest = os.path.join(d, rel)
            if not os.path.exists(dest):
                _get(inc["url"], dest)
    _credit(id_, "modele")
    return chemin

if __name__ == "__main__":
    t, id_ = sys.argv[1], sys.argv[2]
    res = sys.argv[3] if len(sys.argv) > 3 else None
    f = {"texture": texture, "hdri": hdri, "modele": modele}[t]
    print(f(id_, res) if res else f(id_))

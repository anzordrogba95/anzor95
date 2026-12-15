"""Openverse : recherche et telechargement d'images / sons sous licence libre (api.openverse.org).

  python3 openverse.py audio "whoosh" [-n 10] [--commercial] [--modifiable] [--max-duree 10]
  python3 openverse.py image "suspension bridge" [-n 10] [--commercial] [--modifiable]
  python3 openverse.py get audio|image ID DOSSIER     (telecharge + ajoute le credit dans DOSSIER/CREDITS.txt)

--commercial : seulement les licences qui autorisent l'usage commercial (TikTok monetise)
--modifiable : seulement les licences qui autorisent la modification (decoupe, mixage...)
"""
import argparse, json, os, re, sys, urllib.parse, urllib.request

API = "https://api.openverse.org/v1"
UA = {"User-Agent": "openverse-cli/1.0"}

def appel(url, essais=5):
    import time
    for i in range(essais):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == essais - 1:
                raise
            time.sleep(2 * (i + 1))  # limite de debit des requetes anonymes

ROUTE = {"audio": "audio", "image": "images"}

def chercher(kind, q, n, commercial, modifiable, max_duree):
    p = {"q": q, "page_size": max(n * 2, 20) if max_duree else n}
    lt = [x for x, ok in (("commercial", commercial), ("modification", modifiable)) if ok]
    if lt:
        p["license_type"] = ",".join(lt)
    data = appel(f"{API}/{ROUTE[kind]}/?" + urllib.parse.urlencode(p))
    res = []
    for r in data.get("results", []):
        d = (r.get("duration") or 0) / 1000
        if max_duree and kind == "audio" and (not d or d > max_duree):
            continue
        res.append(r)
        if len(res) >= n:
            break
    print(f"{data.get('result_count', 0)} resultats au total pour « {q} » ({kind})")
    for r in res:
        extra = f"{(r.get('duration') or 0) / 1000:5.1f}s" if kind == "audio" else f"{r.get('width')}x{r.get('height')}"
        print(f"  {r['id']}  {extra}  [{r['license'].upper()} {r.get('license_version') or ''}]  "
              f"{r.get('title', '')[:50]!r}  par {r.get('creator') or '?'}  ({r.get('source')})")

def telecharger(kind, ident, dossier):
    r = appel(f"{API}/{ROUTE[kind]}/{ident}/")
    os.makedirs(dossier, exist_ok=True)
    url = r["url"]
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1] or (".mp3" if kind == "audio" else ".jpg")
    nom = re.sub(r"[^a-z0-9]+", "_", (r.get("title") or ident).lower()).strip("_")[:40] or ident
    chemin = os.path.join(dossier, f"{nom}_{ident[:8]}{ext}")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as src, open(chemin, "wb") as dst:
        dst.write(src.read())
    credit = r.get("attribution") or f"{r.get('title')} by {r.get('creator')} ({r['license']})"
    with open(os.path.join(dossier, "CREDITS.txt"), "a") as f:
        f.write(f"{os.path.basename(chemin)} : {credit}\n  source : {r.get('foreign_landing_url')}\n")
    print("OK", chemin)
    print("Credit :", credit)

ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=["audio", "image", "get"])
ap.add_argument("args", nargs="+")
ap.add_argument("-n", type=int, default=10)
ap.add_argument("--commercial", action="store_true")
ap.add_argument("--modifiable", action="store_true")
ap.add_argument("--max-duree", type=float, default=0)
a = ap.parse_args()
try:
    if a.mode == "get":
        telecharger(a.args[0], a.args[1], a.args[2])
    else:
        chercher(a.mode, " ".join(a.args), a.n, a.commercial, a.modifiable, a.max_duree)
except urllib.error.HTTPError as e:
    sys.exit(f"Erreur HTTP {e.code} : {e.read()[:200]!r}")
except urllib.error.URLError as e:
    sys.exit(f"Connexion impossible : {e.reason} (hote du fichier peut-etre non autorise par le reseau)")

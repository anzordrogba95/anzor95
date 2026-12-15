"""Cale une nouvelle narration sur le minutage d'une ancienne, phrase par phrase.
Chaque phrase de la nouvelle voix est étirée (rubberband, sans changer la hauteur)
pour démarrer au même instant que dans l'ancienne voix : les images et bruitages
déjà calés restent synchronisés.
Usage : python caler.py nouvelle.mp3 mots_nouveaux.json mots_anciens.json sortie.wav"""
import sys, json, subprocess, tempfile, os, numpy as np

src, mn, ma, sortie = sys.argv[1:5]
SR = 44100
lire = lambda p: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR),
                                               "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
a = lire(src)
N, A = json.load(open(mn)), json.load(open(ma))
assert [w["mot"] for w in N] == [w["mot"] for w in A], "scripts différents"

# Points de coupe : milieu du silence avant chaque début de phrase
def coupes(M):
    c = []
    for i in range(1, len(M)):
        if M[i - 1]["mot"].rstrip("\"'")[-1:] in ".!?…":
            c.append(i)
    return c
idx = coupes(N)
cn = [0.0] + [(N[i - 1]["fin"] + N[i]["debut"]) / 2 for i in idx] + [len(a) / SR]
ca = [0.0] + [(A[i - 1]["fin"] + A[i]["debut"]) / 2 for i in idx]
# La dernière phrase garde le tempo de sa voisine (pas de cible de fin)
out = np.zeros(int((ca[-1] + 30) * SR), np.float32)
fin_prec = 0.0
mots = [dict(w) for w in N]
tmp = tempfile.mkdtemp()
for k in range(len(cn) - 1):
    seg = a[int(cn[k] * SR):int(cn[k + 1] * SR)]
    dn = len(seg) / SR
    if k + 1 < len(ca):
        tempo = dn / max(ca[k + 1] - ca[k], 0.05)
    else:
        tempo = 1.0
    tempo = min(max(tempo, 0.8), 1.25)
    fi, fo = os.path.join(tmp, "i.wav"), os.path.join(tmp, "o.raw")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", fi],
                   input=seg.tobytes())
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", fi, "-af", f"rubberband=tempo={tempo:.4f}",
                        "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    s = np.frombuffer(r, np.float32).copy()
    debut = max(ca[k], fin_prec)
    n = int(debut * SR)
    f = min(len(s), 441)
    s[:f] *= np.linspace(0, 1, f); s[-f:] *= np.linspace(1, 0, f)
    out[n:n + len(s)] += s
    fin_prec = debut + len(s) / SR
    reel = (len(seg) / SR) / max(len(s) / SR, 1e-3)
    for w in mots:
        for c in ("debut", "fin"):
            t = w.get("_" + c, w[c])
            w["_" + c] = t
            if cn[k] <= t < cn[k + 1] or (k == len(cn) - 2 and t >= cn[k]):
                w[c] = round(debut + (t - cn[k]) / reel, 3)
    print(f"phrase {k:2d}: {cn[k]:6.2f}s -> {debut:6.2f}s  tempo {tempo:.3f}" + ("  (retard)" if debut > ca[k] + 0.01 else ""))
out = out[:int((fin_prec + 0.3) * SR)]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", sortie],
               input=out.tobytes())
json.dump([{"mot": w["mot"], "debut": w["debut"], "fin": w["fin"]} for w in mots], open(os.path.splitext(sortie)[0] + "_mots.json", "w"), indent=0, ensure_ascii=False)
print("durée", round(len(out) / SR, 2))

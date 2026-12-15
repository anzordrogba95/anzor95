"""Mixage : voix + musique (ducking automatique) + bruitages cales a l'image.
python3 mixeur.py DOSSIER        (DOSSIER/voix.mp3 + DOSSIER/bruitages.py -> DOSSIER/mix.wav)
bruitages.py definit CUES = [(fichier, t, gain_dB, options...)], DUREE, MUSIQUE."""
import subprocess, sys, os, runpy
import numpy as np

SONS = "/home/user/sons"
dossier = sys.argv[1]
cfg = runpy.run_path(os.path.join(dossier, "bruitages.py"))
CUES, DUREE = cfg["CUES"], cfg["DUREE"]
# Pas de musique ni de sons d'ambiance (demande de l'utilisateur) : seulement des bruitages ponctuels
AMBIANCES = ("vagues", "oiseaux", "bateau", "voitures", "mouettes", "vent_fort", "vent_long", "moteur", "air_chaud")
CUES = [c for c in CUES if not any(a in c[0] for a in AMBIANCES)]
SFX_DB = cfg.get("SFX_DB", -12)   # bruitages nettement sous la voix

_cache = {}
def analyse(fn):
    """(onset, pic, niveau_pic_dB) du fichier."""
    if fn not in _cache:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", fn, "-ac", "1", "-ar", "8000", "-f", "f32le", "-"],
                             capture_output=True).stdout
        x = np.frombuffer(raw, np.float32); w = 400
        e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "same")) + 1e-9
        db = 20 * np.log10(e); pk = db.max()
        _cache[fn] = (np.argmax(db > pk - 20) / 8000, np.argmax(db) / 8000, pk)
    return _cache[fn]

entrees = ["-i", os.path.join(dossier, "voix.mp3")]
filtres = []
etiquettes = []
for k, cue in enumerate(CUES):
    fn, t, g = cue[0], cue[1], cue[2]
    o = cue[3] if len(cue) > 3 else {}
    chemin = os.path.join(SONS, fn)
    onset, pic, niveau = analyse(chemin)
    ss = o.get("ss", 0.0)
    ancre = o.get("ancre", "pic")
    # instant du fichier source qui doit tomber sur t
    repere = {"pic": pic, "onset": onset, "debut": ss}[ancre]
    if ancre != "debut" and "ss" not in o:
        ss = max(0.0, min(onset, repere) - 0.05)
    debut = t - (repere - ss)
    if debut < 0:
        ss += -debut; debut = 0.0
    d = o.get("d")
    gain = -12.0 - niveau + g + SFX_DB
    entrees += ["-i", chemin]
    idx = len(entrees) // 2 - 1
    f = f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=start={ss:.3f}"
    if d:
        f += f":duration={d:.3f}"
    f += ",asetpts=PTS-STARTPTS"
    if o.get("fi"):
        f += f",afade=t=in:d={o['fi']}"
    if d and o.get("fo", 0.3):
        f += f",afade=t=out:st={max(0, d - o.get('fo', 0.3)):.3f}:d={o.get('fo', 0.3)}"
    f += f",volume={gain:.1f}dB,adelay={int(debut * 1000)}|{int(debut * 1000)}[s{k}]"
    filtres.append(f); etiquettes.append(f"[s{k}]")

n = len(etiquettes)
filtres.append("".join(etiquettes) + f"amix=inputs={n}:normalize=0:dropout_transition=0[sfx]")
filtres.append("[0:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=2dB,asplit=2[voix][cle]")
# les bruitages s'effacent quand la voix parle
filtres.append("[sfx][cle]sidechaincompress=threshold=0.02:ratio=4:attack=10:release=250[sfxd]")
filtres.append(f"[voix][sfxd]amix=inputs=2:normalize=0:duration=longest,atrim=duration={DUREE},"
               "loudnorm=I=-14:TP=-1.0:LRA=11,alimiter=limit=0.84:level=false[out]")
sortie = os.path.join(dossier, "mix.wav")
cmd = ["ffmpeg", "-y", "-v", "error"] + entrees + ["-filter_complex", ";".join(filtres), "-map", "[out]",
                                                    "-ar", "48000", sortie]
subprocess.run(cmd, check=True)
print("OK", sortie, n, "bruitages")

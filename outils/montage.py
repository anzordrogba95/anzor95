"""Sous-titres mot a mot (ASS) + montage final.
python3 montage.py DOSSIER SORTIE.mp4   (DOSSIER contient frames/, voix.mp3, mots.json)"""
import json, re, subprocess, sys, os

dossier, sortie = sys.argv[1], sys.argv[2]
mots = json.load(open(os.path.join(dossier, "mots.json")))
duree = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                       "-of", "csv=p=0", os.path.join(dossier, "voix.mp3")]).decode())

def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

entete = """[Script Info]
ScriptType: v4.00+
PlayResX: 576
PlayResY: 1024

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Mot,Nunito ExtraLight Black,66,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,4.5,2,5,20,20,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
lignes = []
for i, m in enumerate(mots):
    brut = m["mot"]
    mot = re.sub(r"[.,!?…;:\"]", "", brut)
    if not mot:
        continue
    debut = m["debut"]
    suivant = mots[i + 1]["debut"] if i + 1 < len(mots) else duree
    fin = min(suivant, max(m["fin"], debut + 0.25) + 0.6)
    couleur = r"\c&H00D7FF&" if (mot.isupper() and len(mot) > 1) else ""  # mots criés en jaune
    affiche = mot if mot.isupper() and len(mot) > 1 else mot.capitalize()
    pop = r"{\pos(288,330)\fscx80\fscy80\t(0,80,\fscx100\fscy100)" + couleur + "}"
    lignes.append(f"Dialogue: 0,{ts(debut)},{ts(fin)},Mot,,0,0,0,,{pop}{affiche}")
ass = os.path.join(dossier, "sous_titres.ass")
open(ass, "w").write(entete + "\n".join(lignes) + "\n")
print(len(lignes), "mots, voix", duree, "s")

subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24",
                "-i", os.path.join(dossier, "frames", "f_%04d.png"),
                "-i", os.path.join(dossier, "mix.wav" if os.path.exists(os.path.join(dossier, "mix.wav")) else "voix.mp3"),
                "-vf", f"scale=1080:1920:flags=lanczos,unsharp=5:5:0.5:5:5:0.0,ass={ass}:fontsdir=/home/user/piscine/police",
                "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                "-af", "apad", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", sortie], check=True)
print("OK", sortie)

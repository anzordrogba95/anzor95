"""Minutage mot par mot : Whisper (faster-whisper) + alignement sur le script exact.
Usage : python minutage.py audio.mp3 script.txt sortie.json"""
import sys, json, re, difflib, subprocess, numpy as np
from faster_whisper import WhisperModel
audio, script, sortie = sys.argv[1:4]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True).stdout
a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
m = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = m.transcribe(a, language="en", word_timestamps=True, beam_size=5)
wh = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
texte = re.sub(r"\[[^\]]*\]", " ", open(script).read())
mots = texte.split()
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())
sm = difflib.SequenceMatcher(a=[norm(w) for w in mots], b=[norm(w[0]) for w in wh], autojunk=False)
temps = [None] * len(mots)
for blk in sm.get_matching_blocks():
    for k in range(blk.size):
        temps[blk.a + k] = (wh[blk.b + k][1], wh[blk.b + k][2])
# interpole les mots non alignes
for i in range(len(mots)):
    if temps[i] is None:
        av = next((temps[j][1] for j in range(i - 1, -1, -1) if temps[j]), 0.0)
        ap = next((temps[j][0] for j in range(i + 1, len(mots)) if temps[j]), av + 0.3)
        temps[i] = (av, max(av + 0.05, ap))
out = [{"mot": w, "debut": round(t[0], 3), "fin": round(t[1], 3)} for w, t in zip(mots, temps)]
json.dump(out, open(sortie, "w"), indent=0, ensure_ascii=False)
print(len(mots), "mots,", sum(1 for t in sm.get_matching_blocks() for _ in range(t.size)), "alignés")

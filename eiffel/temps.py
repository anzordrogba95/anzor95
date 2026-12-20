"""Minutage : instants des mots (vraie voix si mots.json existe, sinon estimation)."""
import json, os, re
ICI = os.path.dirname(os.path.abspath(__file__))
_f = os.path.join(ICI, "mots.json")
if not os.path.exists(_f): _f = os.path.join(ICI, "mots_estime.json")
MOTS = json.load(open(_f))
_n = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
def W(mot, k=1, fin=False):
    """instant (s) du k-ieme mot commencant par 'mot'"""
    c = 0
    for m in MOTS:
        if _n(m["mot"]).startswith(_n(mot)):
            c += 1
            if c == k: return m["fin"] if fin else m["debut"]
    raise KeyError(mot)
DUREE = MOTS[-1]["fin"] + 0.6
def Wc(mot, k=1, fin=False):
    """comme W mais sensible a la casse et mot exact (ex. 'So' en debut de phrase)"""
    c = 0
    for m in MOTS:
        if re.sub(r"[^A-Za-z0-9]", "", m["mot"]) == mot:
            c += 1
            if c == k: return m["fin"] if fin else m["debut"]
    raise KeyError(mot)

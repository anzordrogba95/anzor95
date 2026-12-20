"""Constantes partagees (scene + precalcul des soldats)."""
FPS = 24
DUREE = 93.8
NF = int(round(DUREE * FPS)) + 1
Z0 = -0.04
# reperes du texte (s)
T = dict(but=5.7, vc=11.5, helico=14.5, jungle=19.7, punji=23.4, trou=24.5, pieux=27.9, hole=30.4, cache=32.9, cadre=33.9,
         feuilles=36.0, piste=39.8, etrange=41.2, pas=43.6, blesse=44.4, helico2=47.1, gel=49.6, pieux2=52.0, ruisseau=52.9,
         herbe=53.8, berge=54.9, pari=58.3, sous=61.3, cuchi=62.2, tunnels=64.7, cuisine=65.4, hopital=66.1, dortoir=66.8,
         combattants=69.3, patrouille=70.7, adapte=72.7, chiens=74.4, sondes=75.3, rats=77.1, lampe=79.6, booby=81.8,
         dix=82.9, peur=88.0, musee=88.8, passages=92.9)
# bloc des tunnels (coupe en y=0, sous la piste)
TX0, TX1, TZ = 2.0, 17.5, -14.0
# couloir superieur (sol du couloir) et puits d'entree
COULOIR_Z = -2.4
PUITS_X = (3.0, 3.6)
# ruisseau
RX = -9.0

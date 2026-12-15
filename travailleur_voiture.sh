#!/bin/bash
# Rend une plage d'images de la video de la voiture (45 s) et pousse les PNG sur la branche rendu-A-B.
# usage : bash travailleur_voiture.sh A B  (branche voit-A-B)
set -u
A=$1; B=$2; REPO=${REPO:-$(cd "$(dirname "$0")" && pwd)}
BR="voit-$A-$B"; OUT="$REPO/rendus/voiture45"
# bibliotheques graphiques manquantes sur certaines machines
(command -v apt-get >/dev/null && { apt-get install -y -q libegl1 libgl1 >/dev/null 2>&1 || { apt-get update -q >/dev/null 2>&1; apt-get install -y -q libegl1 libgl1 >/dev/null 2>&1; }; }) || true
# chemins attendus par les scripts
mkdir -p /home/user
for d in outils assets; do [ -e /home/user/$d ] || ln -s "$REPO/$d" /home/user/$d; done
# Blender en module Python
if [ ! -x /tmp/bpyenv/bin/python ]; then
  python3 -m venv /tmp/bpyenv && /tmp/bpyenv/bin/pip install -q bpy==5.3.1 numpy requests
fi
cd "$REPO"; git fetch -q origin main
# reprise : si la branche existe deja sur origin, on repart de ses images (le conteneur peut redemarrer)
if git fetch -q origin "+$BR:refs/remotes/origin/$BR" 2>/dev/null; then
  git checkout -f -B "$BR" "origin/$BR"
  git -c user.name=Claude -c user.email=noreply@anthropic.com merge -q --no-edit origin/main 2>/dev/null || true
else
  git checkout -f -B "$BR" origin/main; rm -rf "$OUT"
fi
mkdir -p "$OUT"
DERN=$(ls "$OUT"/f_*.png 2>/dev/null | sed 's/.*f_0*//; s/\.png//' | sort -n | tail -1)
DEB=$A; [ -n "$DERN" ] && [ "$DERN" -ge "$A" ] && DEB=$DERN   # la derniere est refaite (peut etre tronquee)
[ "$DEB" -gt "$B" ] && DEB=$B
echo "reprise a partir de $DEB"
REALISTE=1 ACCEL=1 ECHANTILLONS=24 /tmp/bpyenv/bin/python -I voiture/scene_voiture.py --range $DEB:$B --out "$OUT" > /tmp/rendu_voit_$A.log 2>&1 &
PID=$!
pousser() {
  git add rendus/voiture45/*.png 2>/dev/null
  git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "Rendu voiture45 images $A-$B (partiel)" || return 0
  for i in 1 2 3 4; do git -c push.negotiate=true push -q -u origin "$BR" && return 0; sleep $((i*10)); done
}
while kill -0 $PID 2>/dev/null; do sleep 120; pousser; done
pousser
N=$(ls "$OUT"/*.png 2>/dev/null | wc -l); echo "FINI $BR : $N images" | tee /tmp/fini_voit_$A.txt
tail -5 /tmp/rendu_voit_$A.log

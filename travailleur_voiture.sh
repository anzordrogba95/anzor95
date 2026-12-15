#!/bin/bash
# Rend une plage d'images de la video de la voiture (45 s) et pousse les PNG sur la branche rendu-A-B.
# usage : bash travailleur_voiture.sh A B  (branche voit-A-B)
set -u
A=$1; B=$2; REPO=$(cd "$(dirname "$0")" && pwd)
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
cd "$REPO"; git fetch -q origin main; git checkout -B "$BR" origin/main; rm -rf "$OUT"; mkdir -p "$OUT"
REALISTE=1 ACCEL=1 ECHANTILLONS=24 /tmp/bpyenv/bin/python -I voiture/scene_voiture.py --range $A:$B --out "$OUT" > /tmp/rendu_voit_$A.log 2>&1 &
PID=$!
pousser() {
  git add rendus/voiture45/*.png 2>/dev/null
  git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "Rendu voiture45 images $A-$B (partiel)" || return 0
  for i in 1 2 3 4; do git -c push.negotiate=true push -q -f -u origin "$BR" && return 0; sleep $((i*10)); done
}
while kill -0 $PID 2>/dev/null; do sleep 300; pousser; done
pousser
N=$(ls "$OUT"/*.png 2>/dev/null | wc -l); echo "FINI $BR : $N images" | tee /tmp/fini_voit_$A.txt
tail -5 /tmp/rendu_voit_$A.log

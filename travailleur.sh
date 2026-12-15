#!/bin/bash
# Rend une plage d'images de la video des ponts (45 s) et pousse les PNG sur la branche rendu-A-B.
# usage : bash travailleur.sh A B
set -u
A=$1; B=$2; REPO=$(cd "$(dirname "$0")" && pwd)
BR="rendu-$A-$B"; OUT="$REPO/rendus/ponts45"
# chemins attendus par les scripts
mkdir -p /home/user
for d in outils assets; do [ -e /home/user/$d ] || ln -s "$REPO/$d" /home/user/$d; done
# Blender en module Python
if [ ! -x /tmp/bpyenv/bin/python ]; then
  python3 -m venv /tmp/bpyenv && /tmp/bpyenv/bin/pip install -q bpy==5.3.1 numpy requests
fi
cd "$REPO"; git checkout -B "$BR"; mkdir -p "$OUT"
REALISTE=1 ACCEL=1 ECHANTILLONS=24 /tmp/bpyenv/bin/python -I ponts/scene_ponts.py --range $A:$B --out "$OUT" > /tmp/rendu_$A.log 2>&1 &
PID=$!
pousser() {
  git add rendus/ponts45/*.png 2>/dev/null
  git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "Rendu ponts45 images $A-$B (partiel)" || return 0
  for i in 1 2 3 4; do git -c push.negotiate=true push -q -u origin "$BR" && return 0; sleep $((i*10)); done
}
while kill -0 $PID 2>/dev/null; do sleep 300; pousser; done
pousser
N=$(ls "$OUT"/*.png 2>/dev/null | wc -l); echo "FINI $BR : $N images" | tee /tmp/fini_$A.txt
tail -5 /tmp/rendu_$A.log

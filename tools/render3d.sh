#!/usr/bin/env bash
# 基板の完成予想の 3D（部品つき）を描く：bash tools/render3d.sh power_48v
#   → projects/<名前>/3d/ に PNG 3 枚（斜め前・斜め後ろ・真上）と、回して見られる GLB
# Docker の kicad/kicad:10.0 には部品の 3D モデルが入っていないので、基板が使うモデルだけ KiCad 公式（kicad-packages3D）から取ってくる（~/.cache/kicad3d）
set -euo pipefail
cd "$(dirname "$0")/.."
n=${1:?基板の名前}; d=projects/$n; pcb=$d/$n.kicad_pcb; m=${KICAD3D_CACHE:-$HOME/.cache/kicad3d}; o=$d/3d
mkdir -p "$m" "$o"
for f in $(grep -o '(model "[^"]*"' "$pcb" | sed 's/.*DIR}\///; s/"//' | sort -u); do
  [ -s "$m/$f" ] && continue
  mkdir -p "$m/$(dirname "$f")"
  curl -sfL --max-time 60 -o "$m/$f" "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/$f" || echo "モデルが無い（絵に出ない）：$f"
done
ver=$(grep -o "VERSION = '[^']*'" tools/gen_$n.py 2>/dev/null | cut -d"'" -f2 || true)
R="kicad-cli pcb render --quality high --background opaque"
docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -e KICAD10_3DMODEL_DIR=/m -v "$PWD":/r -v "$m":/m:ro -w /r kicad/kicad:10.0 bash -c "
$R -o $o/$n-3d-front.png --rotate '-50,0,25' --perspective --zoom 0.85 --width 1800 --height 1300 --floor $pcb >/dev/null
$R -o $o/$n-3d-back.png --rotate '-60,0,205' --perspective --zoom 0.85 --width 1800 --height 1300 --floor $pcb >/dev/null
$R -o $o/$n-3d-top.png --width 1600 --height 1500 $pcb >/dev/null
kicad-cli pcb export glb --subst-models --include-silkscreen --include-soldermask --include-pads --include-tracks --include-zones -o $o/$n-v${ver:-x}.glb $pcb >/dev/null"
ls -la "$o"

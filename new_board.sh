#!/bin/bash
# 新しい基板を作る：bash new_board.sh <名前>   例：bash new_board.sh esp32_turret
# projects/_template を projects/<名前>/ に写して、ファイル名・題名を <名前> にする
set -euo pipefail
N=${1:?使い方：bash new_board.sh <名前>（英数字と _ ）}
[[ "$N" =~ ^[A-Za-z0-9_-]+$ ]] || { echo "名前は英数字と _ - だけ"; exit 1; }
cd "$(dirname "$0")"
D=projects/$N
[ -e "$D" ] && { echo "$D はもうある"; exit 1; }
cp -r projects/_template "$D"
for f in "$D"/_template.*; do mv "$f" "$D/$N.${f##*.}"; done
sed -i "s/_template/$N/g" "$D/$N.kicad_pro" "$D/$N.kicad_sch" "$D/$N.kicad_pcb"
U=$(cat /proc/sys/kernel/random/uuid 2>/dev/null || python3 -c 'import uuid;print(uuid.uuid4())')
sed -i -E "0,/\(uuid \"[^\"]+\"\)/s//(uuid \"$U\")/" "$D/$N.kicad_sch"
cat > "$D/README.md" <<EOT
# $N

> 状態：設計中｜版：0.1｜使う所：（ロボットのどこ）

## 何の基板か

## つなぐ物

| コネクター | 相手 | 電圧・信号 |
|---|---|---|
| | | |

## 部品表のメモ

## 変えた記録

| 日付 | 版 | 内容 |
|---|---|---|
| $(date +%F) | 0.1 | 作った |
EOT
echo "作った：$D（KiCad で $D/$N.kicad_pro を開く）"

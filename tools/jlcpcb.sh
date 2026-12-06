#!/usr/bin/env bash
# JLCPCB に出すファイルを作る：bash tools/jlcpcb.sh power_48v
#   → output/<基板>/<基板>-jlcpcb.zip（ガーバー＋ドリル。これを https://cart.jlcpcb.com/quote に上げる）
#     output/<基板>/<基板>-部品表.csv・回路図.pdf・基板.pdf・発注メモ.txt
# ERC・DRC にエラーが 1 つでもあれば作らない（配線の途中の基板を発注しないため）。
# kicad-cli が無い PC では Docker（kicad/kicad:10.0）の中で動かす。
set -euo pipefail
cd "$(dirname "$0")/.."
n=${1:?基板の名前（projects の下のフォルダー）}
d=projects/$n
[ -f "$d/$n.kicad_pcb" ] || { echo "無い：$d/$n.kicad_pcb"; exit 1; }
if ! command -v kicad-cli >/dev/null; then
  exec docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/r -w /r kicad/kicad:10.0 bash tools/jlcpcb.sh "$n"
fi
o=output/$n; g=$o/gerber
rm -rf "$g" "$o/$n-jlcpcb.zip"; mkdir -p "$g"
kicad-cli sch erc --severity-error --exit-code-violations -o "$o/erc.rpt" "$d/$n.kicad_sch" >/dev/null || { echo "ERC にエラー → $o/erc.rpt"; exit 1; }
kicad-cli pcb drc --severity-error --exit-code-violations -o "$o/drc.rpt" "$d/$n.kicad_pcb" >/dev/null || { echo "DRC にエラー（つながっていない線も含む）→ $o/drc.rpt"; exit 1; }
# JLCPCB のおすすめの設定：Protel の拡張子・シルクからレジストの穴を引く・X2 とネットの属性は付けない
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
  --subtract-soldermask --no-x2 --no-netlist --check-zones -o "$g/" "$d/$n.kicad_pcb" >/dev/null
kicad-cli pcb export drill --format excellon --drill-origin absolute --excellon-units mm --excellon-zeros-format decimal \
  --excellon-oval-format alternate --excellon-separate-th -o "$g/" "$d/$n.kicad_pcb" >/dev/null
(cd "$g" && python3 -m zipfile -c "../$n-jlcpcb.zip" ./*)
kicad-cli sch export bom --fields 'Reference,Value,Footprint,${QUANTITY}' --labels 'Ref,Value,Footprint,Qty' --group-by 'Value,Footprint' \
  -o "$o/$n-部品表.csv" "$d/$n.kicad_sch" >/dev/null || true
kicad-cli sch export pdf -o "$o/$n-回路図.pdf" "$d/$n.kicad_sch" >/dev/null || true
kicad-cli pcb export pdf --layers F.Cu,B.Cu,F.Silkscreen,Edge.Cuts -o "$o/$n-基板.pdf" "$d/$n.kicad_pcb" >/dev/null || true
python3 - "$d/$n.kicad_pcb" "$d" "$o/$n" > "$o/発注メモ.txt" <<'PY'
import csv, os, sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
# 組み立て（PCBA）も頼むときの 2 枚：BOM（部品表）と CPL（置き場所）。JLCPCB の形・英数字だけ
# 部品の名前（JLC）と LCSC の番号は、基板を作るスクリプトがフットプリントに書いた物。番号が空の部品は JLCPCB の画面で選ぶ
# LCSC の番号が空の部品（足つきの大きい部品）は入れない：自分で付ける。入れると照合の画面に「選択なし」で並ぶだけ
fps = sorted((f for f in b.GetFootprints() if f.HasField('LCSC') and f.GetFieldText('LCSC')), key=lambda f: (f.GetReference()[0], int(''.join(c for c in f.GetReference() if c.isdigit()) or 0)))
if fps:
    groups = {}
    for f in fps:
        groups.setdefault((f.GetFieldText('JLC'), f.GetFPID().GetUniStringLibItemName(), f.GetFieldText('LCSC')), []).append(f.GetReference())
    with open(sys.argv[3] + '-BOM-JLCPCB.csv', 'w', newline='', encoding='ascii') as fh:
        w = csv.writer(fh)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for (c, fp, l), refs in groups.items():
            w.writerow([c, ','.join(refs), fp, l])
    with open(sys.argv[3] + '-CPL-JLCPCB.csv', 'w', newline='', encoding='ascii') as fh:
        w = csv.writer(fh)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for f in fps:
            c = f.GetBoundingBox(False).GetCenter() if f.GetAttributes() & pcbnew.FP_THROUGH_HOLE else f.GetPosition()
            w.writerow([f.GetReference(), f'{pcbnew.ToMM(c.x):.3f}mm', f'{-pcbnew.ToMM(c.y):.3f}mm', 'Top', f'{f.GetOrientationDegrees() % 360:.0f}'])
bb = b.GetBoardEdgesBoundingBox()
w, h = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
drills = sorted({round(pcbnew.ToMM(p.GetDrillSize().x), 2) for f in b.GetFootprints() for p in f.Pads() if p.GetDrillSize().x} | {round(pcbnew.ToMM(t.GetDrillValue()), 2) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA'})
tw = min((pcbnew.ToMM(t.GetWidth()) for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK'), default=0)
print(f'大きさ：{w:.1f} × {h:.1f} mm・{b.GetCopperLayerCount()} 層')
print(f'いちばん細い線：{tw:.2f} mm・いちばん小さい穴：{drills[0]:.2f} mm・いちばん大きい穴：{drills[-1]:.2f} mm')
f = os.path.join(sys.argv[2], 'JLCPCB.md')
print(f'発注の設定は {f} を見る' if os.path.exists(f) else '発注の設定は docs/発注.md を見る')
PY
# 発注に出すファイルを、分かりやすい場所にも置く（GitHub に入れる）：projects/<基板>/発注/<基板>-v<版>-gerber-JLCPCB.zip
ver=$(sed -n "s/^VERSION = '\(.*\)'/\1/p" "tools/gen_$n.py" 2>/dev/null | head -1)
od="$d/発注"; mkdir -p "$od"
find "$od" -maxdepth 1 -name '*.zip' -delete
z="$od/$n-v${ver:-x}-gerber-JLCPCB.zip"
cp "$o/$n-jlcpcb.zip" "$z"
cp "$o/$n-部品表.csv" "$od/$n-部品表.csv" 2>/dev/null || true
find "$od" -maxdepth 1 -name '*-JLCPCB.csv' -delete
for k in BOM CPL; do [ -f "$o/$n-$k-JLCPCB.csv" ] && cp "$o/$n-$k-JLCPCB.csv" "$od/$n-v${ver:-x}-$k-JLCPCB.csv"; done
echo "発注に出すファイル：$z"
echo "できた：$o/$n-jlcpcb.zip"; cat "$o/発注メモ.txt"; ls "$g"

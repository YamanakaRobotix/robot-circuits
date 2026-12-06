"""power_48v の回路図（.kicad_sch）と基板（.kicad_pcb）を作る（KiCad 10 の Docker イメージの中で動かす）

  docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v $PWD:/r -w /r kicad/kicad:10.0 python3 tools/gen_power_48v.py

回路は下の PARTS（部品と、ピン → ネットの対応）が全部。回路図はピンにラベルを付けてつなぐ（線は引かない）。
基板は部品を置いて、ネットを割り当て、裏の全面を GND にする。表の配線はこれから（KiCad で引く）。
直すときは、KiCad で直接直してよい（そのときはこのスクリプトをもう一度動かさない。上書きされる）。
"""
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from sexp import dump, find, libsym, parse, pins, unq  # noqa: E402

NAME = 'power_48v'
VERSION = '0.8'
DATE = '2026-12-06'     # シルクに入れる日付（基板を変えたら直す）
MAKER = 'YamanakaRobotix'
OUT = os.path.join(os.path.dirname(__file__), '..', 'projects', NAME)
FP = '/usr/share/kicad/footprints/'

# 部品：参照・ライブラリの記号・値・フットプリント・{ピン: ネット}・回路図の位置（mm）・基板の位置（mm, 向き）
# 説明は projects/power_48v/README.md
# 注意：KiCad の AMASS（XT60・XT90）のフットプリントは **パッド 1 が −、パッド 2 が ＋**（シルクの ＋／− と、コネクターの形のとおり）。
#       v0.1 の最初の版は 1 を ＋ にしていて、全部のコネクターが逆だった（2026-12-06 に直した）
R_ = 'Resistor_SMD:R_1206_3216Metric'      # v0.5：小さい部品は表面実装（JLCPCB に取り付けまで頼む）。1206 は 1/4 W・200 V
R8_ = 'Resistor_SMD:R_0805_2012Metric'    # v0.8：1206 にベーシックが無い値（47k・330k・16k）は 0805（1/8 W・150 V。かかる電圧は 55 V まで・熱は 60 mW まで）
LED_ = 'LED_SMD:LED_0805_2012Metric'
XT60F, XT60M = 'Connector_AMASS:AMASS_XT60-F_1x02_P7.20mm_Vertical', 'Connector_AMASS:AMASS_XT60-M_1x02_P7.20mm_Vertical'
ZD_ = 'Diode_SMD:D_SOD-123'
CC_ = 'Capacitor_SMD:C_0805_2012Metric'
YK = [9, 30, 72]                 # 出口 1〜3 のいちばん上の高さ（v0.4：アーム用の出口をやめた。3 つ目は前の 4 つ目の場所のまま）（ヒューズ → その下に XT60）
# JLCPCB の組み立て用：値 → (英数字だけの名前（型番）, LCSC の番号)。空の部品は BOM に入れない（自分で付ける）
# v0.8：**追加料金のかからない部品だけ**（ベーシックと「優先」Preferred Extended。拡張は 1 種類ごとに 3 ドル）。
#       2026-12-06 に JLCPCB のベーシック・優先の一覧（cdfer.github.io/jlcpcb-parts-database）で 1 つずつ確かめた。在庫と区分は変わるので、発注の画面でも見る
R_LCSC = {'47k': ('0805', 'C17713'), '330k': ('0805', 'C17629'), '16k': ('0805', 'C17490'),          # 47k はベーシック、330k・16k は優先
          '100k': ('1206', 'C17900'), '10R': ('1206', 'C17903'), '4.7k': ('1206', 'C17936'), '1M': ('1206', 'C17927'), '1k': ('1206', 'C4410')}   # ベーシック


def jlc_part(ref, val, fp):
    v = val.split('（')[0].strip().replace('Ω', 'R').replace('µ', 'u')
    if ref.startswith('R') and 'SMD' in fp:
        v = v.replace(' 1%', '')
        return v + ' 1% ' + R_LCSC[v][0], R_LCSC[v][1]
    if ref == 'R3': return '47R 3W axial (wirewound or metal oxide)', ''
    if ref in ('Q1', 'Q2'): return 'IRFB4110PBF', ''      # 自分で付ける（JLCPCB では C2650。足つきを頼むと Standard の料金になる）
    if ref == 'Q3': return 'IRLB4030PBF', ''          # 自分で付ける（JLCPCB では C2663）
    if ref == 'D1': return 'BZT52C12 SOD-123', 'C19077410'        # 優先
    if ref == 'D3': return 'SMCJ54CA', 'C41411761'                # 優先
    if ref == 'D4': return 'SS510C SMC', 'C18199190'              # 優先（100 V 5 A）
    if ref == 'D5': return 'LED red 0805', 'C84256'           # NCD0805R1（ベーシック）
    if ref.startswith('D'): return 'LED green 0805', 'C2297'
    if ref == 'U1': return 'LM393DR2G SOIC-8', 'C7955'
    if ref == 'U2': return 'CJ431 SOT-23', 'C3113'                # ベーシック（TL431 と同じ・±0.5%）
    if ref == 'C3': return '100nF 100V X7R 0805', 'C28233'         # ベーシック
    if ref in ('C4', 'C5'): return '100nF 50V X7R 0805', 'C49678'
    if ref.startswith('C'): return '1000uF 63V low-ESR radial D18 P7.5', ''
    if ref == 'J11': return 'XT60PB-M (vertical)', ''
    if ref == 'J3': return 'B2B-XH-A', ''
    if ref == 'J9': return 'B4B-XH-A', ''
    if ref == 'JP1': return 'Pin header 1x2 2.54mm', ''
    if ref.startswith('J'): return 'XT60PB-F (vertical)', ''
    if ref == 'F3': return 'Keystone 3568 mini blade fuse holder', ''
    if ref.startswith('F'): return 'ATO blade fuse holder PCB (Littelfuse 2-pin)', ''
    return '', ''          # 取り付け穴など：部品ではない


P = lambda *a: a                 # (参照, 記号, 値, フットプリント, {ピン: ネット}, 基板の位置)
PARTS = [
    # ---- 入力・逆接続の保護（v0.5：小さい部品は表面実装＝JLCPCB に付けてもらう。大きい部品は足つき） ----
    # 入力は XT60 だけ（v0.6：XT90 はやめた。2026-12-06、ユーザー「XT60 で統一」）
    P('J11', 'Connector_Generic:Conn_01x02', 'XT60 電池', XT60M, {'1': 'BAT_IN-', '2': 'BAT_IN+'}, (6, 39, 90)),
    P('Q1', 'robot:Q_NMOS_GDS', 'IRFB4110（100V 4mΩ・TO-220）', 'Package_TO_SOT_THT:TO-220-3_Vertical', {'1': 'RP_G', '2': 'BAT_IN-', '3': 'GND'}, (13.3, 33, 270)),
    P('Q2', 'robot:Q_NMOS_GDS', 'IRFB4110（100V 4mΩ・TO-220）', 'Package_TO_SOT_THT:TO-220-3_Vertical', {'1': 'RP_G', '2': 'BAT_IN-', '3': 'GND'}, (15.2, 48.7, 90)),
    P('R1', 'Device:R', '47k', R8_, {'1': 'RP_G', '2': 'VBUS'}, (21.2, 48.5, 90)),
    P('R2', 'Device:R', '100k', R_, {'1': 'RP_G', '2': 'GND'}, (23.7, 48.5, 90)),
    P('D1', 'Device:D_Zener', '12V（BZT52C12・SOD-123）', ZD_, {'1': 'RP_G', '2': 'GND'}, (26.2, 48.5, 90)),
    # ---- 主スイッチ（非常停止）・プリチャージ ----
    P('J2', 'Connector_Generic:Conn_01x02', 'XT60 主スイッチ・非常停止へ', XT60F, {'1': 'BAT_IN+', '2': 'VBUS'}, (6, 21.6, 90)),
    P('R3', 'Device:R', '47Ω 3W（巻線か酸化金属）', 'Resistor_THT:R_Axial_DIN0516_L15.5mm_D5.0mm_P20.32mm_Horizontal', {'1': 'BAT_IN+', '2': 'PRE_A'}, (14, 25.82, 90)),
    P('J3', 'Connector_Generic:Conn_01x02', 'プリチャージのボタンへ', 'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical', {'1': 'PRE_A', '2': 'VBUS'}, (19.8, 3.9, 0)),
    P('R4', 'Device:R', '47k', R8_, {'1': 'VBUS', '2': 'LED_BUS'}, (30, 6.2, 0)),
    P('D2', 'Device:LED', '緑 VBUS', LED_, {'1': 'GND', '2': 'LED_BUS'}, (34.5, 6.2, 180)),
    # ---- バス：コンデンサー・TVS ----
    # でかいコンデンサー（1000µF × 4。63 V 品なら 2200µF も同じ足）：回生で電圧がはね上がる速さを落として、ブレーキ回路が入るまでの時間をかせぐ
    P('C1', 'Device:C_Polarized', '1000µF 63V 以上 低ESR', 'Capacitor_THT:CP_Radial_D18.0mm_P7.50mm', {'1': 'VBUS', '2': 'GND'}, (23.95, 17, 0)),
    P('C2', 'Device:C_Polarized', '1000µF 63V 以上 低ESR', 'Capacitor_THT:CP_Radial_D18.0mm_P7.50mm', {'1': 'VBUS', '2': 'GND'}, (42.65, 17, 0)),
    P('C6', 'Device:C_Polarized', '1000µF 63V 以上 低ESR', 'Capacitor_THT:CP_Radial_D18.0mm_P7.50mm', {'1': 'VBUS', '2': 'GND'}, (23.95, 35.7, 0)),
    P('C7', 'Device:C_Polarized', '1000µF 63V 以上 低ESR', 'Capacitor_THT:CP_Radial_D18.0mm_P7.50mm', {'1': 'VBUS', '2': 'GND'}, (42.65, 35.7, 0)),
    P('C3', 'Device:C', '100nF 100V（0805）', CC_, {'1': 'VBUS', '2': 'GND'}, (43, 6.2, 0)),
    P('D3', 'Device:D_TVS', 'SMCJ54CA（両方向・1.5KE62CA と同じくらい）', 'Diode_SMD:D_SMC', {'1': 'VBUS', '2': 'GND'}, (23.6, 57.1, 270)),
    # ---- 回生のブレーキ（バスが決めた電圧を超えたら抵抗で熱にする。JP1 開＝12S：54.8 V で入り 53.1 V で切れる／JP1 閉＝6S：28.6 V・27.8 V（v0.8：330k と 16k）） ----
    P('J8', 'Connector_Generic:Conn_01x02', 'XT60 ブレーキ抵抗へ', XT60F, {'1': 'VBUS', '2': 'BRK_D'}, (6, 50, 270)),
    P('D4', 'Device:D_Schottky', 'SS510（100V 5A・SMC）', 'Diode_SMD:D_SMC', {'1': 'VBUS', '2': 'BRK_D'}, (14.2, 56.6, 270)),
    P('Q3', 'robot:Q_NMOS_GDS', 'IRLB4030（100V・ロジックレベル・TO-220）', 'Package_TO_SOT_THT:TO-220-3_Vertical', {'1': 'BRK_G', '2': 'BRK_D', '3': 'GND'}, (11.7, 66, 0)),
    P('R5', 'Device:R', '10Ω', R_, {'1': 'BRK_G', '2': 'BRK_DRV'}, (22.3, 66.3, 0)),
    P('R6', 'Device:R', '100k', R_, {'1': 'GND', '2': 'BRK_G'}, (22.3, 63.9, 180)),
    P('R12', 'Device:R', '47k', R8_, {'1': 'VBUS', '2': 'LED_BRK'}, (18.9, 54.2, 270)),
    P('D5', 'Device:LED', '赤 ブレーキ中', LED_, {'1': 'BRK_D', '2': 'LED_BRK'}, (18.9, 58.3, 90)),
    P('U1', 'robot:LM393_DIP8', 'LM393（SOIC-8。B の側を使う）', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', {'1': None, '2': 'GND', '3': 'GND', '4': 'GND', '5': 'VSENSE', '6': 'VREF', '7': 'BRK_DRV', '8': '+5V'}, (31.2, 58.9, 0)),
    P('C5', 'Device:C', '100nF', CC_, {'1': 'GND', '2': '+5V'}, (31.2, 54.6, 0)),
    P('U2', 'Reference_Voltage:TL431DBZ', 'TL431（2.495V・SOT-23。1＝K・2＝REF・3＝A）', 'Package_TO_SOT_SMD:SOT-23', {'1': 'VREF', '2': 'VREF', '3': 'GND'}, (48.2, 55.34, 0)),
    P('R11', 'Device:R', '1k', R_, {'1': '+5V', '2': 'VREF'}, (43.7, 55.34, 0)),
    P('R7', 'Device:R', '4.7k', R_, {'1': 'BRK_DRV', '2': '+5V'}, (36.7, 56.8, 90)),
    P('R10', 'Device:R', '1M', R_, {'1': 'BRK_DRV', '2': 'VSENSE'}, (39.7, 59.72, 270)),
    P('R9', 'Device:R', '16k 1%', R8_, {'1': 'VSENSE', '2': 'GND'}, (45.2, 63.4, 270)),
    P('R8', 'Device:R', '330k 1%', R8_, {'1': 'VBUS', '2': 'VSENSE'}, (51.2, 50.1, 270)),
    P('JP1', 'Connector_Generic:Conn_01x02', '6S のとき短絡（12S は開）', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {'1': 'VBUS', '2': 'SENSE_J'}, (55.2, 47.1, 0)),
    P('R19', 'Device:R', '330k 1%', R8_, {'1': 'SENSE_J', '2': 'VSENSE'}, (55.2, 54, 270)),
    P('C4', 'Device:C', '100nF', CC_, {'1': 'VSENSE', '2': 'GND'}, (48.2, 63.1, 270)),
    # ---- 5 V（市販の降圧モジュールを載せる。出口 4 のヒューズの先から取る）・電圧の見張り ----
    P('J9', 'Connector_Generic:Conn_01x04', '5V 降圧モジュールへ（入力 60V 以上の物）', 'Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical', {'1': 'OUT3', '2': 'GND', '3': '+5V', '4': 'GND'}, (47, 70.6, 0)),
]
# ---- 出口（ヒューズ付きの XT60 × 3。上から VESC 左・VESC 右・そのほか） ----
# v0.7：ヒューズと XT60 を縦向きにして横に並べる（左からヒューズ・XT60）。＋（OUT）は下の足
YO = [20.2, 41.0, 62.0]          # 出口 1〜3 の ＋ の足の高さ
for _k, (_yo, _fuse, _fp, _fx, _name) in enumerate(zip(YO, ('30A ATO', '30A ATO', '10A ミニ'),
                                                        ('Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin',) * 2 + ('Fuse:Fuseholder_Blade_Mini_Keystone_3568',),
                                                        ((65.2, 9.2), (65.2, 9.2), (66.0, 9.8)), ('VESC 左', 'VESC 右', 'そのほか'))):
    _o, _l = f'OUT{_k + 1}', f'LED_O{_k + 1}'
    PARTS += [P(f'F{_k + 1}', 'Device:Fuse', _fuse, _fp, {'1': 'VBUS', '2': _o}, (_fx[0], _yo - _fx[1], 270)),
              P(f'J{_k + 4}', 'Connector_Generic:Conn_01x02', f'XT60 {_name}', XT60F, {'1': 'GND', '2': _o}, (73.4, _yo - 7.2, 270)),
              P(f'R{_k + 15}', 'Device:R', '47k', R8_, {'1': _o, '2': _l}, (59.3, _yo - 1.46, 90)),
              P(f'D{_k + 7}', 'Device:LED', f'緑 出口 {_k + 1}', LED_, {'1': 'GND', '2': _l}, (59.3, _yo - 5.76, 270))]
PARTS += [
    # ---- ERC 用の電源の印 ----
    P('#FLG01', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': '+5V'}, None),
    P('#FLG02', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'GND'}, None),
    # ---- 取り付け穴（M3 × 4。角から 4 mm） ----
    P('H1', 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {}, (4, 4, 0)),
    P('H2', 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {}, (76, 4, 0)),
    P('H3', 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {}, (4, 71, 0)),
    P('H4', 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {}, (76, 71, 0)),
]
# 回路図の位置は並べるだけ（線は引かず、ピンのラベルでつなぐ）：横 25 mm・縦 32 mm の升目に順に置く
PARTS = [(r, l, v, f, n, (30 + 25 * (i % 14), 35 + 32 * (i // 14)), pl) for i, (r, l, v, f, n, pl) in enumerate(PARTS)]
BOARD_W, BOARD_H = 80.0, 75.0  # JLCPCB のいちばん安い大きさ（100 × 100 mm まで）

U = lambda: str(uuid.uuid4())


# LM393（DIP-8）を 1 つの箱で描いた記号（KiCad の標準の記号は 3 つの部分に分かれていて、このスクリプトでは扱いにくい）
def _pin(kind, x, y, ang, name, num):
    return (f'(pin {kind} line (at {x} {y} {ang}) (length 2.54) (name "{name}" (effects (font (size 1.27 1.27)))) '
            f'(number "{num}" (effects (font (size 1.27 1.27)))))')


LM393 = ('(symbol "LM393_DIP8" (exclude_from_sim no) (in_bom yes) (on_board yes) '
         '(property "Reference" "U" (at 0 8.89 0) (effects (font (size 1.27 1.27)))) '
         '(property "Value" "LM393_DIP8" (at 0 -8.89 0) (effects (font (size 1.27 1.27)))) '
         '(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) '
         '(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) '
         '(symbol "LM393_DIP8_0_1" (rectangle (start -7.62 6.35) (end 7.62 -6.35) (stroke (width 0.254) (type default)) (fill (type background)))) '
         '(symbol "LM393_DIP8_1_1" '
         + ' '.join(_pin(k, x, y, a, n, i) for k, x, y, a, n, i in [
             ('open_collector', -10.16, 3.81, 0, 'OUTA', 1), ('input', -10.16, 1.27, 0, 'IN-A', 2), ('input', -10.16, -1.27, 0, 'IN+A', 3), ('power_in', -10.16, -3.81, 0, 'GND', 4),
             ('input', 10.16, -3.81, 180, 'IN+B', 5), ('input', 10.16, -1.27, 180, 'IN-B', 6), ('open_collector', 10.16, 1.27, 180, 'OUTB', 7), ('power_in', 10.16, 3.81, 180, 'VCC', 8)])
         + '))')


def custom_symbols():
    """Q_NMOS のピン（D・G・S）を番号（1＝G・2＝D・3＝S、TO-220・TO-263 のパッドの番号）にした記号"""
    s = libsym('Device:Q_NMOS')
    txt = dump(s).replace('"Q_NMOS', '"Q_NMOS_GDS')
    for a, b in (('"G"', '"1"'), ('"D"', '"2"'), ('"S"', '"3"')):
        txt = txt.replace(f'(number {a}', f'(number {b}')
    return {'robot:Q_NMOS_GDS': parse(txt)[0], 'robot:LM393_DIP8': parse(LM393)[0]}


CUSTOM = custom_symbols()


def symbol(lid):
    return CUSTOM[lid] if lid in CUSTOM else libsym(lid)


def lib_entry(lid):
    s = [c for c in symbol(lid)]
    s[1] = f'"{lid}"'
    return dump(s, 1)


def sch():
    root = U()
    libs = sorted({p[1] for p in PARTS})
    out = ['(kicad_sch', '\t(version 20231120)', '\t(generator "eeschema")', '\t(generator_version "8.0")', f'\t(uuid "{root}")', '\t(paper "A2")',
           '\t(title_block\n\t\t(title "電源基板（6S〜12S・試作）")\n\t\t(rev "' + VERSION + '")\n\t\t(company "YamanakaRobotix")\n'
           '\t\t(comment 1 "80 × 75 mm・小さい部品は表面実装（組み立ても発注）。XT60 入力・逆接続の保護・プリチャージ・ヒューズ付き XT60 × 4・回生のブレーキ（6S／12S）")\n\t)',
           '\t(lib_symbols']
    out += ['\t\t' + lib_entry(lid) for lid in libs]
    out.append('\t)')
    used = set()
    for ref, lid, val, fp, nets, (X, Y), _ in PARTS:
        ps = [p for p in pins(symbol(lid)) if p['unit'] in (0, 1)]
        props = [('Reference', ref, (X, Y - 6), ref.startswith('#')), ('Value', val, (X, Y + 6), ref.startswith('#')), ('Footprint', fp, (X, Y), True), ('Datasheet', '', (X, Y), True)]
        body = [f'(lib_id "{lid}")', f'(at {X} {Y} 0)', '(unit 1)', '(exclude_from_sim no)', f'(in_bom {"no" if ref.startswith(("#", "H")) else "yes"})',
                '(on_board yes)', '(dnp no)', f'(uuid "{U()}")']
        for k, v, (px, py), hide in props:
            body.append(f'(property "{k}" "{v}" (at {px} {py} 0) (effects (font (size 1.27 1.27)){" (hide yes)" if hide else ""}))')
        body += [f'(pin "{p["num"]}" (uuid "{U()}"))' for p in ps]
        body.append(f'(instances (project "{NAME}" (path "/{root}" (reference "{ref}") (unit 1))))')
        out.append('\t(symbol ' + ' '.join(body) + ')')
        for p in ps:
            x, y = round(X + p['x'], 2), round(Y - p['y'], 2)
            net = nets.get(p['num'])
            if net is None:
                out.append(f'\t(no_connect (at {x} {y}) (uuid "{U()}"))')
                continue
            used.add(net)
            ang = (-(p['ang'] + 180)) % 360   # 本体と反対の向きに文字を出す（回路図は y が下向き）
            just = 'right' if ang == 180 else 'left'
            out.append(f'\t(label "{net}" (at {x} {y} {0 if ang == 180 else int(ang)}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid "{U()}"))')
    out.append(f'\t(sheet_instances (path "/" (page "1")))')
    out.append(')')
    open(os.path.join(OUT, f'{NAME}.kicad_sch'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    return used


# ---- 基板の銅：大電流は面（ゾーン）で流す。裏は全面 GND（リード部品の GND の足はそのまま裏へ）。細い信号は下の TRACKS ----
HV = ['BAT_IN+', 'BAT_IN-', 'VBUS', 'OUT1', 'OUT2', 'OUT3', 'BRK_D', 'PRE_A', 'SENSE_J']   # 電池の電圧がかかるネット（すき間を広く）
# VBUS の面：まん中の大きい面 ＋ ヒューズへの出っぱり 4 本 ＋ 左下（ブレーキの XT60・ダイオード）＋ 左上（主スイッチから）
# v0.7（80 × 75 mm）：左の列＝XT60 × 3（上から 主スイッチ・電池・ブレーキ抵抗）、そのすぐ右の列＝プリチャージの抵抗と FET × 3、まん中＝コンデンサー、右＝ヒューズと出口
_VBUS = [(0.5, 8.0), (7.6, 8.0), (7.6, 0.5), (69.2, 0.5), (69.2, 56.5), (57.6, 56.5), (57.6, 52.1), (27.3, 52.1), (27.3, 55.4), (10.3, 55.4), (10.3, 53.3), (0.5, 53.3),
         (0.5, 46.3), (10.3, 46.3), (10.3, 50.9), (17.8, 50.9), (17.8, 17.3), (0.5, 17.3)]
ZONES = [
    ('BAT_IN+', 'F', 2, [(0.5, 18.5), (10.4, 18.5), (10.4, 23.6), (16.4, 23.6), (16.4, 27.9), (10.4, 27.9), (10.4, 34.9), (0.5, 34.9)]),   # 電池の ＋ → 主スイッチ・プリチャージの抵抗
    ('BAT_IN-', 'F', 2, [(0.5, 36.1), (10.3, 36.1), (10.3, 31.5), (17.7, 31.5), (17.7, 47.5), (10.3, 47.5), (10.3, 45.2), (0.5, 45.2)]),   # 電池の − → Q1・Q2 のドレイン
    ('VBUS', 'F', 1, _VBUS),
    ('BRK_D', 'F', 2, [(0.5, 54.0), (10.0, 54.0), (10.0, 57.0), (19.9, 57.0), (19.9, 61.5), (19.6, 61.5), (19.6, 68.2), (0.5, 68.2)]),
] + [(f'OUT{k + 1}', 'F', 2, [(57.9, y - 1.2), (61.2, y - 1.2), (61.2, y - 3.3), (79.5, y - 3.3), (79.5, y + 6.5), (61.2, y + 6.5), (61.2, y + 3.3), (57.9, y + 3.3)]) for k, y in enumerate(YO)]
KEEPOUT_F = []
KEEPOUT_B = []
GND_VIAS = [(25.75, 59.3), (25.75, 61.7)]   # TVS（D3）の GND を太く裏へ
GND_DIR = {('U2', '3'): (0, 1), ('D3', '2'): (1, 0), ('U1', '4'): (0, 1)}
# 細い信号の線：(ネット, 層, 太さ mm, 点の列)。点は (x, y) か '部品.パッド'（そのパッドの中心）
TRACKS = [
    # 逆接続の保護のゲート（Q1 と Q2 のあいだは裏）
    ('RP_G', 'F', 0.4, ['Q2.1', (18, 48.7), (19.3, 49.96), 'R1.1', 'R2.1', 'D1.1']),
    ('RP_G', 'B', 0.4, ['Q1.1', (11.0, 33), (11.0, 48.7), 'Q2.1']),
    ('PRE_A', 'F', 1.0, ['R3.2', (16.2, 3.9), 'J3.1']),
    ('LED_BUS', 'F', 0.4, ['R4.2', 'D2.2']),
    # 回生のブレーキ
    ('LED_BRK', 'F', 0.4, ['R12.2', 'D5.2']),
    ('BRK_G', 'F', 0.4, ['Q3.1', (11.7, 68.3), (19.0, 68.3), 'R5.1', 'R6.2']),
    ('BRK_DRV', 'F', 0.4, ['U1.7', 'R7.1', 'R10.1', (41.4, 58.26)]),
    ('BRK_DRV', 'B', 0.4, [(41.4, 58.26), (41.4, 68.9), (25.9, 68.9), (25.9, 66.3)]),
    ('BRK_DRV', 'F', 0.4, [(25.9, 66.3), 'R5.2']),
    ('VSENSE', 'F', 0.4, ['U1.5', (34.8, 60.81), (35.17, 61.18), 'R10.2', (45.2, 61.18), (48.2, 61.18), (51.2, 61.18), (51.2, 55.46), 'R8.2']),
    ('VSENSE', 'F', 0.4, [(51.2, 55.46), 'R19.2']),
    ('VSENSE', 'F', 0.4, [(45.2, 61.18), 'R9.1']),
    ('VSENSE', 'F', 0.4, [(48.2, 61.18), 'C4.1']),
    ('SENSE_J', 'F', 0.6, ['JP1.2', 'R19.1']),
    ('VREF', 'F', 0.4, ['U1.6', (38.1, 59.54)]),
    ('VREF', 'B', 0.4, [(38.1, 59.54), (38.1, 56.8), (46.4, 56.8), (46.4, 57.3)]),
    ('VREF', 'F', 0.4, ['R11.2', (46.4, 55.34), (46.4, 54.39), 'U2.1']),
    ('VREF', 'F', 0.4, [(46.4, 55.34), (46.4, 56.29), 'U2.2']),
    ('VREF', 'F', 0.4, [(46.4, 56.29), (46.4, 57.3)]),
    ('+5V', 'F', 0.4, ['C5.2', (33.68, 54.6), 'U1.8']),
    ('+5V', 'F', 0.4, [(33.68, 55.34), 'R7.2', (39.7, 55.34), 'R11.1']),
    ('+5V', 'F', 0.4, [(39.7, 55.34), (39.7, 54.1)]),
    ('+5V', 'B', 0.5, [(39.7, 54.1), (57.7, 54.1), (57.7, 68.6), (52, 68.6), 'J9.3']),
    ('GND', 'F', 2.0, ['D3.2', (25.75, 60.5)]),
    # 5 V モジュールの入力（出口 3 のヒューズの先から）
    ('OUT3', 'F', 0.6, [(60.2, 64.6), (60.2, 73.0), (47, 73.0), 'J9.1']),
] + [(f'LED_O{k + 1}', 'F', 0.4, [f'R{k + 15}.2', f'D{k + 7}.2']) for k in range(len(YO))]
SIG_VIAS = [('BRK_DRV', 41.4, 58.26), ('BRK_DRV', 25.9, 66.3), ('VREF', 38.1, 59.54), ('VREF', 46.4, 57.3), ('+5V', 39.7, 54.1)]
ZONE_CLEARANCE = 1.0             # 面とほかの銅のすき間 [mm]（docs/決まり.md：48 V の線は 1 mm 以上。IPC-2221 の外層・51〜100 V は 0.6 mm 以上）


def add_zones(b, nets):
    """大電流の面・裏の GND・線を通さない所を足す（route_power_48v.py からも使う）"""
    import pcbnew
    mm = pcbnew.FromMM
    layer = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}

    def zone(pts, ly):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer[ly])
        ol = z.Outline()
        ol.NewOutline()
        for x, y in pts:
            ol.Append(mm(x), mm(y))
        b.Add(z)
        return z

    edge = [(0.5, 0.5), (BOARD_W - 0.5, 0.5), (BOARD_W - 0.5, BOARD_H - 0.5), (0.5, BOARD_H - 0.5)]
    for net, ly, prio, pts in [('GND', 'B', 0, edge)] + ZONES:
        z = zone(pts, ly)
        z.SetNet(nets[net])
        z.SetAssignedPriority(prio)
        z.SetMinThickness(mm(0.3))
        z.SetLocalClearance(mm(ZONE_CLEARANCE))
        z.SetThermalReliefGap(mm(0.5))
        z.SetThermalReliefSpokeWidth(mm(0.6))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)   # パッドとべったりつなぐ（細い橋にしない。大電流）
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    for ly, polys in (('F', KEEPOUT_F), ('B', KEEPOUT_B)):
        for pts in polys:
            z = zone(pts, ly)
            z.SetIsRuleArea(True)
            z.SetDoNotAllowTracks(True)
            z.SetDoNotAllowVias(True)
            z.SetDoNotAllowZoneFills(False)
            z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False)


def on_zone(b, pad):
    """このパッドは、同じネットの面（埋まった銅）の上にあるか"""
    import pcbnew
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetCode() != pad.GetNetCode():
            continue
        for ly in (pcbnew.F_Cu, pcbnew.B_Cu):
            if z.IsOnLayer(ly) and pad.IsOnLayer(ly) and z.HitTestFilledArea(ly, pad.GetPosition()):
                return True
    return False




def gnd_stubs(b, gnd):
    """表の GND のパッド（面に乗っていない物）から、短い線とビアで裏の GND へ"""
    import pcbnew
    mm = pcbnew.FromMM
    for f in b.GetFootprints():
        c = f.GetBoundingBox(False).GetCenter()
        for pad in f.Pads():
            if pad.GetNetCode() != gnd.GetNetCode() or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or on_zone(b, pad):
                continue
            p = pad.GetPosition()
            dx, dy = GND_DIR.get((f.GetReference(), pad.GetNumber()), (p.x - c.x, p.y - c.y))
            if abs(dx) >= abs(dy):
                dx, dy, half = (1 if dx > 0 else -1), 0, pad.GetBoundingBox().GetWidth() / 2
            else:
                dx, dy, half = 0, (1 if dy > 0 else -1), pad.GetBoundingBox().GetHeight() / 2
            q = pcbnew.VECTOR2I(int(p.x + dx * (half + mm(0.9))), int(p.y + dy * (half + mm(0.9))))
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(p)
            t.SetEnd(q)
            t.SetWidth(mm(0.5))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(gnd)
            b.Add(t)
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(q)
            v.SetWidth(pcbnew.F_Cu, mm(0.8))
            v.SetDrill(mm(0.4))
            v.SetNet(gnd)
            b.Add(v)


def pcb():
    import pcbnew
    b = pcbnew.BOARD()
    ds = b.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    nets = {}
    for n in sorted({n for p in PARTS for n in p[4].values() if n}):
        ni = pcbnew.NETINFO_ITEM(b, '/' + n)   # 回路図のネットの名前（ラベルは先頭に / が付く）と同じにする
        b.Add(ni)
        nets[n] = ni
    mm = pcbnew.FromMM
    for ref, lid, val, fp, pinnets, _, place in PARTS:
        if not fp or place is None:
            continue
        lib, name = fp.split(':')
        f = pcbnew.FootprintLoad(FP + lib + '.pretty', name)
        if f is None:
            raise SystemExit(f'フットプリントが無い：{fp}')
        f.SetFPID(pcbnew.LIB_ID(lib, name))
        f.SetReference(ref)
        if ref.startswith('H') or ref in ('J2', 'J3', 'J8', 'J11', 'J4', 'J5', 'J6', 'J9'):          # 取り付け穴の名前は刷らない（上の 2 つが基板の外にはみ出して、JLCPCB の寸法の読み取りを狂わせないように）
            f.Reference().SetVisible(False)
        f.SetValue(val)
        _c, _l = jlc_part(ref, val, lib + ':' + name)
        f.SetField('JLC', _c)
        f.SetField('LCSC', _l)
        for _k in ('JLC', 'LCSC'):          # 基板には刷らない（見えない・Fab の層）
            f.GetField(_k).SetVisible(False)
            f.GetField(_k).SetLayer(pcbnew.F_Fab)
        x, y, rot = place
        f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        f.SetOrientationDegrees(rot)
        small = not ref.startswith(('J1', 'J2', 'J4', 'J5', 'J6', 'J7', 'J8', 'F', 'Q', 'D3', 'D4')) and not (ref.startswith('C') and 'CP_Radial' in fp)
        for pad in f.Pads():
            n = pinnets.get(pad.GetNumber())
            if n:
                pad.SetNet(nets[n])
            if small and (ref, pad.GetNumber()) not in (('U2', '2'),):   # （この 2 つは、となりの線で橋が 1 本しか出ないので、べったり）
            # 小さい部品の足は、面と細い橋（サーマル）でつなぐ：べったりだと熱が逃げて、はんだが付けにくい。大電流の足はべったり
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        if 'CP_Radial' in fp:   # 大きいコンデンサーの番号は、円の中に（となりの円と重ならないように）
            f.Reference().SetPosition(pcbnew.VECTOR2I(mm(x - 0.5), mm(y + 4.5)))
        b.Add(f)
    # 外形
    e = 0.1   # 外形の線の太さのぶん内側に（発注の画面で 100 mm を超えたと数えられないように。外形は 99.8 × 99.8 mm）
    pts = [(e, e), (BOARD_W - e, e), (BOARD_W - e, BOARD_H - e), (e, BOARD_H - e)]
    for i in range(4):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(pts[i][0]), mm(pts[i][1])))
        s.SetEnd(pcbnew.VECTOR2I(mm(pts[(i + 1) % 4][0]), mm(pts[(i + 1) % 4][1])))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        b.Add(s)
    for x, y in GND_VIAS:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        v.SetWidth(pcbnew.F_Cu, mm(1.4))
        v.SetDrill(mm(0.8))
        v.SetNet(nets['GND'])
        b.Add(v)
    ly = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}
    padpos = {f'{f.GetReference()}.{pad.GetNumber()}': (pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)) for f in b.GetFootprints() for pad in f.Pads()}
    if os.environ.get('PADS'):
        for k, v in sorted(padpos.items()):
            print(k, round(v[0], 2), round(v[1], 2))
    for net, layer, w, pts in TRACKS:
        pts = [padpos[q] if isinstance(q, str) else q for q in pts]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
            t.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
            t.SetWidth(mm(w))
            t.SetLayer(ly[layer])
            t.SetNet(nets[net])
            b.Add(t)
    for net, x, y in SIG_VIAS:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        v.SetWidth(pcbnew.F_Cu, mm(0.8))
        v.SetDrill(mm(0.4))
        v.SetNet(nets[net])
        b.Add(v)
    add_zones(b, nets)
    # 文字（シルク）：表は端子の名前・＋／−・LED の意味・電源の入れ方・作った人・日付と版（ロゴは入れない）。裏は名前と版だけ
    def sign(ref):   # XT60 の出口：パッドの並びのとおりに「- 名前 +」（GND の側が −）
        f = next(x for x in b.GetFootprints() if x.GetReference() == ref)
        pads = sorted(f.Pads(), key=lambda q: q.GetPosition().x)
        return ['-' if q.GetNetname().endswith('GND') else '+' for q in pads]

    def text(txt, x, y, size, back=False, bold=False):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(txt)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        t.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(max(0.15, size * (0.2 if bold else 0.15))))
        if back:
            t.SetMirrored(True)
        b.Add(t)

    for txt, x, y, size in [(f'{NAME} v{VERSION}', 38, 1.6, 1.1), ('6S-12S 50.4V MAX 30A', 38, 3.3, 0.8),
                            ('J2 SWITCH', 6.4, 9.6, 0.8), ('J11 BATT', 6.2, 44.6, 0.8), ('J8 BRAKE R', 6.6, 62.6, 0.8),
                            ('+', 11.6, 30.4, 1.2), ('-', 11.6, 40.6, 1.2),
                            ('J3 PRE', 21.5, 8.6, 0.8), ('PWR', 38.5, 6.2, 0.8), ('BRK', 21.6, 58.3, 0.8), ('ON=6S', 61.5, 48.4, 0.8),
                            ('J4 VESC L 30A', 68, 5.6, 0.8), ('J5 VESC R 30A', 68, 25.6, 0.8), ('J6 AUX 10A', 68, 46.6, 0.8), ('J9 5V DC-DC', 63.5, 70.4, 0.8),
                            ('1 SW OFF  2 BATTERY', 31, 70.2, 0.8), ('3 HOLD PRE 2s  4 SW ON', 31, 71.7, 0.8), ('12S: JP1 OFF + 58V FUSE', 31, 73.5, 0.8)]:
        text(txt, x, y, size)
    for yo in YO:                       # 出口：上の足が −（GND）・下の足が ＋
        text('-', 78.6, yo - 7.2, 1.2)
        text('+', 78.6, yo, 1.2)
    # 裏
    text(MAKER, 40, 23.0, 1.6, back=True, bold=True)
    text(f'{NAME} v{VERSION}', 40, 26.3, 1.2, back=True)
    text(DATE, 40, 28.6, 1.0, back=True)
    text('github.com/YamanakaRobotix', 40, 30.8, 0.8, back=True)
    text('/robot-circuits', 40, 32.3, 0.8, back=True)
    text('POWER ON: 1 SWITCH OFF  2 CONNECT BATTERY', 40, 40.5, 0.8, back=True)
    text('3 HOLD PRECHARGE 2s  4 SWITCH ON  5 RELEASE', 40, 42.1, 0.8, back=True)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    gnd_stubs(b, nets['GND'])
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(os.path.join(OUT, f'{NAME}.kicad_pcb'))


def project():
    """設計ルール（JLCPCB の 2 層・銅 1 oz で作れる値）とネットクラスを .kicad_pro に書く"""
    import json
    f = os.path.join(OUT, f'{NAME}.kicad_pro')
    d = json.load(open(f, encoding='utf-8'))
    ds = d.setdefault('board', {}).setdefault('design_settings', {})
    ds.setdefault('rules', {}).update(min_clearance=0.2, min_track_width=0.25, min_via_diameter=0.6, min_through_hole_diameter=0.3,
                                      min_via_annular_width=0.15, min_copper_edge_clearance=0.4, min_hole_clearance=0.25, min_hole_to_hole=0.5)
    base = dict(bus_width=12, diff_pair_gap=0.25, diff_pair_via_gap=0.25, diff_pair_width=0.2, line_style=0, microvia_diameter=0.3, microvia_drill=0.1,
                pcb_color='rgba(0, 0, 0, 0.000)', schematic_color='rgba(0, 0, 0, 0.000)', wire_width=6, priority=2147483647)
    d['net_settings'] = {
        'classes': [dict(base, name='Default', clearance=0.3, track_width=0.4, via_diameter=0.8, via_drill=0.4),
                    dict(base, name='HV', clearance=0.6, track_width=0.6, via_diameter=1.0, via_drill=0.5, priority=0)],
        'meta': {'version': 4}, 'net_colors': None, 'netclass_assignments': None,
        'netclass_patterns': [{'netclass': 'HV', 'pattern': '/' + n} for n in HV],
    }
    json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)


def robot_lib():
    """共通ライブラリ lib/robot.kicad_sym に、ここで作った記号が無ければ入れる（KiCad で回路図を開いたときに見つかるように）"""
    f = os.path.join(os.path.dirname(__file__), '..', 'lib', 'robot.kicad_sym')
    s = open(f, encoding='utf-8').read()
    for lid, sym in CUSTOM.items():
        name = lid.split(':')[1]
        if f'"{name}"' in s:
            continue
        sym = [c for c in sym]
        sym[1] = f'"{name}"'
        s = s.rstrip().rstrip(')').rstrip() + '\n\t' + dump(sym, 1) + '\n)\n'
    open(f, 'w', encoding='utf-8').write(s)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    robot_lib()
    used = sch()
    project()
    pcb()
    print(f'回路図と基板を作った：{len(PARTS)} 個の部品・{len(used)} 本のネット → {os.path.relpath(OUT)}')

"""power_48v の回路図（.kicad_sch）と基板（.kicad_pcb）を作る（KiCad 10 の Docker イメージの中で動かす）

  docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v $PWD:/r -w /r kicad/kicad:10.0 python3 tools/gen_power_48v.py

回路は下の PARTS（部品と、ピン → ネットの対応）が全部。回路図はピンにラベルを付けてつなぐ（線は引かない）。
基板は部品を置いて、ネットを割り当て、裏の全面を GND にする。表の配線はこれから（KiCad で引く）。
直すときは、KiCad で直接直してよい（そのときはこのスクリプトをもう一度動かさない。上書きされる）。
"""
import math
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from sexp import dump, find, libsym, parse, pins, unq  # noqa: E402

NAME = 'power_48v'
VERSION = '0.2'
OUT = os.path.join(os.path.dirname(__file__), '..', 'projects', NAME)
FP = '/usr/share/kicad/footprints/'

# 部品：参照・ライブラリの記号・値・フットプリント・{ピン: ネット}・回路図の位置（mm）・基板の位置（mm, 向き）
# 説明は projects/power_48v/README.md
# 注意：KiCad の AMASS（XT60・XT90）のフットプリントは **パッド 1 が −、パッド 2 が ＋**（シルクの ＋／− と、コネクターの形のとおり）。
#       v0.1 の最初の版は 1 を ＋ にしていて、全部のコネクターが逆だった（2026-12-06 に直した）
PARTS = [
    # ---- 入力・逆接続の保護 ----
    ('J1', 'Connector_Generic:Conn_01x02', 'XT90 電池', 'Connector_AMASS:AMASS_XT90PW-M_1x02_P10.90mm_Horizontal', {'1': 'BAT_IN-', '2': 'BAT_IN+'}, (30, 40), (12, 36, 90)),
    # 入力はどちらか片方だけ（XT90 か XT60。中でつながっているので、使わないほうにはふたをする）
    ('J11', 'Connector_Generic:Conn_01x02', 'XT60 電池（J1 とどちらか片方）', 'Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal', {'1': 'BAT_IN-', '2': 'BAT_IN+'}, (30, 20), (12, 58, 90)),
    ('Q1', 'robot:Q_NMOS_GDS', 'IPB017N10N5（100V 1.7mΩ）', 'Package_TO_SOT_SMD:TO-263-2', {'1': 'RP_G', '2': 'BAT_IN-', '3': 'GND'}, (60, 40), (27, 44, 180)),
    ('Q2', 'robot:Q_NMOS_GDS', 'IPB017N10N5（100V 1.7mΩ）', 'Package_TO_SOT_SMD:TO-263-2', {'1': 'RP_G', '2': 'BAT_IN-', '3': 'GND'}, (80, 40), (27, 66, 180)),
    ('R1', 'Device:R', '47k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'VBUS', '2': 'RP_G'}, (100, 40), (49.6, 55, 180)),
    ('R2', 'Device:R', '100k', 'Resistor_SMD:R_0805_2012Metric', {'1': 'RP_G', '2': 'GND'}, (115, 40), (44.5, 57, 270)),
    ('D1', 'Device:D_Zener', '12V', 'Diode_SMD:D_SOD-123', {'1': 'RP_G', '2': 'GND'}, (130, 40), (43, 62.5, 0)),
    # ---- 主スイッチ（非常停止）・プリチャージ ----
    ('J2', 'Connector_Generic:Conn_01x02', 'XT90 主スイッチ・非常停止へ', 'Connector_AMASS:AMASS_XT90PW-M_1x02_P10.90mm_Horizontal', {'1': 'BAT_IN+', '2': 'VBUS'}, (30, 75), (26, 12, 0)),
    ('R3', 'Device:R', '47Ω 5W', 'Resistor_THT:R_Axial_Power_L25.0mm_W6.4mm_P30.48mm', {'1': 'BAT_IN+', '2': 'PRE_A'}, (60, 75), (27, 24, 0)),
    ('J3', 'Connector_Generic:Conn_01x02', 'プリチャージのボタンへ', 'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical', {'1': 'PRE_A', '2': 'VBUS'}, (80, 75), (63, 24, 0)),
    ('R4', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'VBUS', '2': 'LED_BUS'}, (100, 75), (70, 13, 0)),
    ('D2', 'Device:LED', '緑 VBUS', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'LED_BUS'}, (115, 75), (76, 13, 180)),
    # ---- バス：コンデンサー・TVS ----
    # でかいコンデンサー（合わせて 4,000µF）：回生で電圧がはね上がる速さを落として、ブレーキ回路が入るまでの時間をかせぐ
    ('C1', 'Device:C_Polarized', '1000µF 100V 低ESR', 'Capacitor_THT:CP_Radial_D18.0mm_P7.50mm', {'1': 'VBUS', '2': 'GND'}, (30, 110), (58, 45, 0)),
    ('C2', 'Device:C_Polarized', '1000µF 100V 低ESR', 'Capacitor_THT:CP_Radial_D18.0mm_P7.50mm', {'1': 'VBUS', '2': 'GND'}, (45, 110), (78, 45, 0)),
    ('C6', 'Device:C_Polarized', '1000µF 100V 低ESR', 'Capacitor_THT:CP_Radial_D18.0mm_P7.50mm', {'1': 'VBUS', '2': 'GND'}, (100, 110), (58, 67, 0)),
    ('C7', 'Device:C_Polarized', '1000µF 100V 低ESR', 'Capacitor_THT:CP_Radial_D18.0mm_P7.50mm', {'1': 'VBUS', '2': 'GND'}, (115, 110), (78, 67, 0)),
    ('C3', 'Device:C', '1µF 100V', 'Capacitor_SMD:C_1206_3216Metric', {'1': 'VBUS', '2': 'GND'}, (60, 110), (63, 88, 90)),
    ('D3', 'Device:D_TVS', 'SMCJ58CA', 'Diode_SMD:D_SMC', {'1': 'VBUS', '2': 'GND'}, (80, 110), (56, 88, 90)),
    # ---- 出口（ヒューズ付きの XT60） ----
    ('F1', 'Device:Fuse', '30A ATO', 'Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin', {'1': 'VBUS', '2': 'OUT1'}, (30, 145), (100, 24, 0)),
    ('J4', 'Connector_Generic:Conn_01x02', 'XT60 VESC 左', 'Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', {'1': 'GND', '2': 'OUT1'}, (45, 145), (128, 31.2, 270)),
    ('R15', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'OUT1', '2': 'LED_O1'}, (60, 145), (116, 18.8, 90)),
    ('D7', 'Device:LED', '緑 出口 1', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'LED_O1'}, (75, 145), (116, 13.6, 270)),
    ('F2', 'Device:Fuse', '30A ATO', 'Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin', {'1': 'VBUS', '2': 'OUT2'}, (95, 145), (100, 46, 0)),
    ('J5', 'Connector_Generic:Conn_01x02', 'XT60 VESC 右', 'Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', {'1': 'GND', '2': 'OUT2'}, (110, 145), (128, 53.2, 270)),
    ('R16', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'OUT2', '2': 'LED_O2'}, (125, 145), (116, 40.8, 90)),
    ('D8', 'Device:LED', '緑 出口 2', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'LED_O2'}, (140, 145), (116, 35.6, 270)),
    ('F3', 'Device:Fuse', '15A ミニ', 'Fuse:Fuseholder_Blade_Mini_Keystone_3568', {'1': 'VBUS', '2': 'OUT3'}, (30, 175), (100, 66.3, 0)),
    ('J6', 'Connector_Generic:Conn_01x02', 'XT60 アーム', 'Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', {'1': 'GND', '2': 'OUT3'}, (45, 175), (128, 75.2, 270)),
    ('R17', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'OUT3', '2': 'LED_O3'}, (60, 175), (116, 62.8, 90)),
    ('D9', 'Device:LED', '緑 出口 3', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'LED_O3'}, (75, 175), (116, 57.6, 270)),
    ('F4', 'Device:Fuse', '10A ミニ', 'Fuse:Fuseholder_Blade_Mini_Keystone_3568', {'1': 'VBUS', '2': 'OUT4'}, (95, 175), (100, 88.3, 0)),
    ('J7', 'Connector_Generic:Conn_01x02', 'XT60 そのほか', 'Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', {'1': 'GND', '2': 'OUT4'}, (110, 175), (128, 97.2, 270)),
    ('R18', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'OUT4', '2': 'LED_O4'}, (125, 175), (116, 84.8, 90)),
    ('D10', 'Device:LED', '緑 出口 4', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'LED_O4'}, (140, 175), (116, 79.6, 270)),
    # ---- 回生のブレーキ（バスが 57.4 V を超えたら抵抗で熱にする。56.3 V で止める） ----
    ('J8', 'Connector_Generic:Conn_01x02', 'XT60 ブレーキ抵抗へ', 'Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', {'1': 'VBUS', '2': 'BRK_D'}, (190, 40), (52.8, 118, 180)),
    ('D4', 'Device:D_Schottky', 'STPS10H100（100V 10A）', 'Diode_SMD:D_SMC', {'1': 'VBUS', '2': 'BRK_D'}, (210, 40), (55.8, 107, 0)),
    ('Q3', 'robot:Q_NMOS_GDS', 'IRLB4030（100V・ロジックレベル）', 'Package_TO_SOT_THT:TO-220-3_Vertical', {'1': 'BRK_G', '2': 'BRK_D', '3': 'GND'}, (230, 40), (66, 110, 0)),
    ('R5', 'Device:R', '10Ω', 'Resistor_SMD:R_0805_2012Metric', {'1': 'BRK_DRV', '2': 'BRK_G'}, (250, 40), (70.6, 116, 180)),
    ('R6', 'Device:R', '10k', 'Resistor_SMD:R_0805_2012Metric', {'1': 'BRK_G', '2': 'GND'}, (265, 40), (67.5, 117.5, 270)),
    ('R12', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'VBUS', '2': 'LED_BRK'}, (280, 40), (50, 101, 0)),
    ('D5', 'Device:LED', '赤 ブレーキ中', 'LED_SMD:LED_0805_2012Metric', {'1': 'BRK_D', '2': 'LED_BRK'}, (295, 40), (57.5, 101, 180)),
    ('U1', 'Comparator:LMV331', 'LMV331', 'Package_TO_SOT_SMD:SOT-23-5', {'1': 'VSENSE', '2': 'GND', '3': 'VREF', '4': 'BRK_DRV', '5': '+5V'}, (210, 80), (80, 107.5, 180)),
    ('R7', 'Device:R', '4.7k', 'Resistor_SMD:R_0805_2012Metric', {'1': '+5V', '2': 'BRK_DRV'}, (235, 80), (75.5, 108, 90)),
    ('R8', 'Device:R', '220k 1%', 'Resistor_SMD:R_1206_3216Metric', {'1': 'VBUS', '2': 'VSENSE'}, (250, 80), (90, 98.5, 270)),
    ('R9', 'Device:R', '10k 1%', 'Resistor_SMD:R_0805_2012Metric', {'1': 'VSENSE', '2': 'GND'}, (265, 80), (91.5, 103, 0)),
    ('C4', 'Device:C', '100nF', 'Capacitor_SMD:C_0805_2012Metric', {'1': 'VSENSE', '2': 'GND'}, (280, 80), (91.5, 105.5, 0)),
    ('R10', 'Device:R', '1M', 'Resistor_SMD:R_0805_2012Metric', {'1': 'BRK_DRV', '2': 'VSENSE'}, (295, 80), (80, 112, 0)),
    ('U2', 'Reference_Voltage:TL431DBV', 'TL431（2.495V）', 'Package_TO_SOT_SMD:SOT-23-5', {'3': 'VREF', '4': 'VREF', '5': 'GND'}, (210, 115), (85.5, 103.5, 180)),
    ('R11', 'Device:R', '1k', 'Resistor_SMD:R_0805_2012Metric', {'1': '+5V', '2': 'VREF'}, (230, 115), (85.5, 99.5, 180)),
    ('C5', 'Device:C', '100nF', 'Capacitor_SMD:C_0805_2012Metric', {'1': '+5V', '2': 'GND'}, (245, 115), (75.5, 113.5, 0)),
    # ---- 5 V（市販の降圧モジュールを載せる）・電圧の見張り ----
    ('J9', 'Connector_Generic:Conn_01x04', '5V 降圧モジュールへ（入力 60V 以上の物）', 'Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical', {'1': 'VBUS', '2': 'GND', '3': '+5V', '4': 'GND'}, (190, 155), (88, 119, 0)),
    ('J10', 'Connector_Generic:Conn_01x03', 'ESP32 へ（5V・電圧・GND）', 'Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical', {'1': '+5V', '2': 'VMON', '3': 'GND'}, (215, 155), (105, 119, 0)),
    ('R13', 'Device:R', '220k 1%', 'Resistor_SMD:R_1206_3216Metric', {'1': 'VBUS', '2': 'VMON'}, (235, 155), (98, 98.5, 270)),
    ('R14', 'Device:R', '12k 1%', 'Resistor_SMD:R_0805_2012Metric', {'1': 'VMON', '2': 'GND'}, (250, 155), (98, 103, 270)),
    ('D6', 'Device:D_Zener', '3.3V', 'Diode_SMD:D_SOD-123', {'1': 'VMON', '2': 'GND'}, (265, 155), (101, 102.5, 270)),
    # ---- ERC 用の電源の印 ----
    ('#FLG01', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': '+5V'}, (190, 190), None),
    ('#FLG02', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'GND'}, (205, 190), None),
    # ---- 取り付け穴 ----
    ('H1', 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {}, (230, 190), (4, 4, 0)),
    ('H2', 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {}, (240, 190), (136, 4, 0)),
    ('H3', 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {}, (250, 190), (4, 126, 0)),
    ('H4', 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {}, (260, 190), (136, 126, 0)),
]
BOARD_W, BOARD_H = 140.0, 130.0
WIDE = {'BAT_IN+', 'BAT_IN-', 'VBUS', 'GND', 'OUT1', 'OUT2', 'OUT3', 'OUT4', 'BRK_D'}   # 大電流（太い線・面で）

U = lambda: str(uuid.uuid4())


def custom_symbols():
    """Q_NMOS のピン（D・G・S）を番号（1＝G・2＝D・3＝S、TO-220・TO-263 のパッドの番号）にした記号"""
    s = libsym('Device:Q_NMOS')
    txt = dump(s).replace('"Q_NMOS', '"Q_NMOS_GDS')
    for a, b in (('"G"', '"1"'), ('"D"', '"2"'), ('"S"', '"3"')):
        txt = txt.replace(f'(number {a}', f'(number {b}')
    return {'robot:Q_NMOS_GDS': parse(txt)[0]}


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
    out = ['(kicad_sch', '\t(version 20231120)', '\t(generator "eeschema")', '\t(generator_version "8.0")', f'\t(uuid "{root}")', '\t(paper "A3")',
           '\t(title_block\n\t\t(title "48V 電源基板（試作）")\n\t\t(rev "0.2")\n\t\t(company "YamanakaRobotix")\n'
           '\t\t(comment 1 "XT90／XT60 入力・逆接続の保護・プリチャージ・ヒューズ付き XT60 × 4・回生のブレーキ")\n\t)',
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


# ---- 基板の銅：大電流は面（ゾーン）で流す。細い信号は tools/route_power_48v.py（自動配線）で引く ----
Y0 = [24, 46, 68, 90]            # 出口 1〜4 の高さ（ヒューズの出口と XT60 の ＋ を同じ高さに並べて、まっすぐ短く）
HV = ['BAT_IN+', 'BAT_IN-', 'VBUS', 'OUT1', 'OUT2', 'OUT3', 'OUT4', 'BRK_D', 'PRE_A']   # 電池の電圧がかかるネット（すき間を広く）
# 面：(ネット, 層, 優先度, 多角形)。優先度の高い面が先に埋まり、低い面はそこを避ける
ZONES = [
    ('BAT_IN+', 'F', 3, [(0.5, 10.5), (18, 10.5), (18, 8), (31, 8), (31, 29.5), (8.5, 29.5), (8.5, 48.8), (14.2, 48.8), (14.2, 52.8), (8.5, 52.8), (8.5, 54), (0.5, 54)]),
    ('BAT_IN+', 'B', 3, [(0.5, 10.5), (18, 10.5), (18, 8), (31, 8), (31, 29.5), (20, 29.5), (20, 54), (0.5, 54)]),   # 裏：XT60（J11）の ＋ を J1 の − の脇を通して上へ
    ('BAT_IN-', 'F', 2, [(9.5, 31), (31.2, 31), (31.2, 75), (9.5, 75)]),                    # 入力の − → Q1・Q2 のドレイン（タブ）
    ('GND', 'F', 2, [(32.3, 36), (48, 36), (48, 74), (32.3, 74)]),                          # Q1・Q2 のソース → ビアで裏の GND へ
    ('VBUS', 'F', 1, [(32.3, 6.5), (103, 6.5), (103, 98.3), (55.2, 98.3), (55.2, 122), (45, 122), (45, 76), (49.5, 76), (49.5, 34.5), (32.3, 34.5)]),
    ('GND', 'F', 2, [(53, 80), (66, 80), (66, 87.6), (61.5, 87.6), (61.5, 86.3), (53, 86.3)]),   # TVS・C3 の GND（ビア 4 本で裏へ）
    ('BRK_D', 'F', 2, [(56.4, 99.8), (72.5, 99.8), (72.5, 113), (63.8, 113), (63.8, 121.5), (56.4, 121.5)]),
] + [(f'OUT{k + 1}', 'F', 2, [(106.2, y - 12), (131, y - 12), (131, y + 3.6), (106.2, y + 3.6)]) for k, y in enumerate(Y0)]   # 幅 15.6 mm（LED の所だけ 8 mm）
# 表で線・ビアを通さない所（大電流の通り道を細い線で切らない）
KEEPOUT_F = [
    [(0.5, 8), (31.2, 8), (31.2, 75), (0.5, 75)],
    [(32.3, 6.5), (55, 6.5), (55, 34.5), (32.3, 34.5)],
    [(92.5, 6.5), (114, 6.5), (114, 95.5), (92.5, 95.5)],
] + [[(114, y - 5), (131, y - 5), (131, y + 3.6), (114, y + 3.6)] for y in Y0]
KEEPOUT_B = [[(0.5, 8), (31, 8), (31, 29.5), (20, 29.5), (20, 54), (0.5, 54)]]
# GND のビア（Q1・Q2 のソースの面を裏の GND へ。穴 0.8 mm・1 本 約 3 A として Q1 に 16 本・Q2 に 17 本）＋ TVS・C3 の GND
_C = (38.8, 41.1, 43.4, 45.7)
GND_VIAS = ([(x, y) for x in _C for y in (37.5, 40, 42.5, 45)] + [(x, y) for x in _C for y in (49.5, 52, 65.7)]
            + [(38.8, 57), (38.8, 59.5), (38.8, 62), (43.2, 60), (45.7, 60.1)] + [(x, 81.5) for x in (54.5, 57.5, 60.5, 63.5)])
GND_DIR = {('U2', '5'): (0, 1)}   # GND のビアを出す向きを決め打ちする所：{(部品, パッド): (dx, dy)}
# 細い信号の線：(ネット, 層, 太さ mm, 点の列)。パッドの中心を通る所で必ず折る（つながりの判定のため）
TRACKS = [
    # 逆接続の保護のゲート（RP_G）：GND の面の東の端を通す（ソースからビアへの道を切らない）
    ('RP_G', 'F', 0.4, [(34.65, 46.54), (47, 46.54), (47, 55), (48.14, 55)]),
    ('RP_G', 'F', 0.4, [(34.65, 68.54), (47, 68.54), (47, 55)]),
    ('RP_G', 'F', 0.4, [(47, 55), (44.5, 55), (41.35, 55), (41.35, 62.5)]),
    ('RP_G', 'F', 0.4, [(44.5, 55), (44.5, 56.09)]),
    ('PRE_A', 'F', 1.0, [(57.48, 24), (63, 24)]),
    ('LED_BUS', 'F', 0.4, [(71.46, 13), (75.06, 13)]),
    ('LED_BRK', 'F', 0.4, [(51.46, 101), (56.56, 101)]),
] + [(f'LED_O{k + 1}', 'F', 0.4, [(116, y - 6.66), (116, y - 9.46)]) for k, y in enumerate(Y0)] + [
    # 回生のブレーキの判定（LMV331）
    ('VSENSE', 'F', 0.4, [(90, 99.96), (90.59, 103), (90.55, 105.5), (90.55, 108.45), (81.14, 108.45), (81.14, 112), (80.91, 112)]),
    ('VREF', 'F', 0.4, [(81.14, 106.55), (83, 106.55), (83, 102.55), (84.36, 102.55), (84.36, 101.3), (84.59, 101.3), (86.64, 101.3), (86.64, 102.55)]),
    ('VREF', 'F', 0.4, [(84.59, 99.5), (84.59, 101.3)]),
    ('BRK_DRV', 'F', 0.4, [(78.86, 106.55), (77.2, 106.55), (77.2, 107.09), (75.5, 107.09), (73.3, 107.09), (73.3, 116), (71.51, 116)]),
    ('BRK_DRV', 'F', 0.4, [(77.2, 107.09), (77.2, 112), (79.09, 112)]),
    ('BRK_G', 'F', 0.4, [(69.69, 116), (67.5, 116.59), (66, 115.09), (66, 110)]),
    # 5 V：表はパッドからビアまで、裏で配る
    ('+5V', 'F', 0.4, [(78.86, 108.45), (78.6, 110)]),
    ('+5V', 'F', 0.4, [(75.5, 108.91), (75.5, 110.6), (75.5, 112.2), (74.55, 113.5)]),
    ('+5V', 'F', 0.4, [(86.41, 99.5), (88, 99.5)]),
    ('+5V', 'B', 0.5, [(78.6, 110), (80, 111.4), (80, 115.5)]),
    ('+5V', 'B', 0.5, [(75.5, 110.6), (75.5, 115.5), (80, 115.5), (88, 115.5), (93, 115.5), (105, 115.5), (105, 119)]),
    ('+5V', 'B', 0.5, [(88, 99.5), (88, 115.5)]),
    ('+5V', 'B', 0.5, [(93, 115.5), (93, 119)]),
    # 電圧の見張り（ESP32 へ）・5 V モジュールの入力
    ('VMON', 'F', 0.4, [(98, 99.96), (98, 100.85), (98, 102.09)]),
    ('VMON', 'F', 0.4, [(98, 100.85), (101, 100.85), (107.5, 100.85), (107.5, 119)]),
    ('VBUS', 'F', 0.6, [(95.6, 97), (95.6, 114.5), (88, 114.5), (88, 119)]),
]
SIG_VIAS = [('+5V', 78.6, 110), ('+5V', 75.5, 110.6), ('+5V', 88, 99.5)]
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
    for n in sorted({n for p in PARTS for n in p[4].values()}):
        ni = pcbnew.NETINFO_ITEM(b, n)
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
        f.SetReference(ref)
        f.SetValue(val)
        x, y, rot = place
        f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        f.SetOrientationDegrees(rot)
        for pad in f.Pads():
            n = pinnets.get(pad.GetNumber())
            if n:
                pad.SetNet(nets[n])
        b.Add(f)
    # 外形
    pts = [(0, 0), (BOARD_W, 0), (BOARD_W, BOARD_H), (0, BOARD_H)]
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
    for net, layer, w, pts in TRACKS:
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
    # 文字（シルク）
    for txt, x, y, size in [(f'power_48v v{VERSION}  13S 54.6V MAX', 100, 126.5, 1.5), ('BATTERY IN  XT90 or XT60 (ONE ONLY)', 22, 80, 1.2), ('SWITCH / E-STOP', 31, 19, 1.2),
                            ('BRAKE R', 38, 118, 1.2), ('VESC L 30A', 119, 29.5, 1.0), ('VESC R 30A', 119, 51.5, 1.0), ('ARM 15A', 119, 73.5, 1.0), ('AUX 10A', 119, 95.5, 1.0),
                            ('PRECHARGE', 63, 29, 1.0), ('5V DC-DC', 91.5, 124.5, 1.0), ('ESP32', 107.5, 124.5, 1.0)]:
        t = pcbnew.PCB_TEXT(b)
        t.SetText(txt)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(max(0.15, size * 0.15)))
        b.Add(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    gnd_stubs(b, nets['GND'])
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(os.path.join(OUT, f'{NAME}.kicad_pcb'))


def project():
    """設計ルール（JLCPCB の 2 層・銅 2 oz で作れる値）とネットクラスを .kicad_pro に書く"""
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
        'netclass_patterns': [{'netclass': 'HV', 'pattern': n} for n in HV],
    }
    json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)


def robot_lib():
    """共通ライブラリ lib/robot.kicad_sym に Q_NMOS_GDS が無ければ入れる（KiCad で回路図を開いたときに見つかるように）"""
    f = os.path.join(os.path.dirname(__file__), '..', 'lib', 'robot.kicad_sym')
    s = open(f, encoding='utf-8').read()
    if '"Q_NMOS_GDS"' in s:
        return
    sym = [c for c in CUSTOM['robot:Q_NMOS_GDS']]
    sym[1] = '"Q_NMOS_GDS"'
    s = s.rstrip().rstrip(')').rstrip() + '\n\t' + dump(sym, 1) + '\n)\n'
    open(f, 'w', encoding='utf-8').write(s)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    robot_lib()
    used = sch()
    project()
    pcb()
    print(f'回路図と基板を作った：{len(PARTS)} 個の部品・{len(used)} 本のネット → {os.path.relpath(OUT)}')

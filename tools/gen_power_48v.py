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
OUT = os.path.join(os.path.dirname(__file__), '..', 'projects', NAME)
FP = '/usr/share/kicad/footprints/'

# 部品：参照・ライブラリの記号・値・フットプリント・{ピン: ネット}・回路図の位置（mm）・基板の位置（mm, 向き）
# 説明は projects/power_48v/README.md
PARTS = [
    # ---- 入力・逆接続の保護 ----
    ('J1', 'Connector_Generic:Conn_01x02', 'XT90 電池', 'Connector_AMASS:AMASS_XT90PW-M_1x02_P10.90mm_Horizontal', {'1': 'BAT_IN+', '2': 'BAT_IN-'}, (30, 40), (12, 30, 90)),
    ('Q1', 'robot:Q_NMOS_GDS', 'IPB017N10N5（100V 1.7mΩ）', 'Package_TO_SOT_SMD:TO-263-2', {'1': 'RP_G', '2': 'BAT_IN-', '3': 'GND'}, (60, 40), (32, 62, 0)),
    ('Q2', 'robot:Q_NMOS_GDS', 'IPB017N10N5（100V 1.7mΩ）', 'Package_TO_SOT_SMD:TO-263-2', {'1': 'RP_G', '2': 'BAT_IN-', '3': 'GND'}, (80, 40), (32, 80, 0)),
    ('R1', 'Device:R', '47k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'BAT_IN+', '2': 'RP_G'}, (100, 40), (45, 55, 90)),
    ('R2', 'Device:R', '100k', 'Resistor_SMD:R_0805_2012Metric', {'1': 'RP_G', '2': 'GND'}, (115, 40), (45, 60, 90)),
    ('D1', 'Device:D_Zener', '12V', 'Diode_SMD:D_SOD-123', {'1': 'RP_G', '2': 'GND'}, (130, 40), (45, 65, 0)),
    # ---- 主スイッチ（非常停止）・プリチャージ ----
    ('J2', 'Connector_Generic:Conn_01x02', 'XT90 主スイッチ・非常停止へ', 'Connector_AMASS:AMASS_XT90PW-M_1x02_P10.90mm_Horizontal', {'1': 'BAT_IN+', '2': 'VBUS'}, (30, 75), (12, 70, 90)),
    ('R3', 'Device:R', '47Ω 5W', 'Resistor_THT:R_Axial_Power_L25.0mm_W6.4mm_P30.48mm', {'1': 'BAT_IN+', '2': 'PRE_A'}, (60, 75), (40, 92, 0)),
    ('J3', 'Connector_Generic:Conn_01x02', 'プリチャージのボタンへ', 'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical', {'1': 'PRE_A', '2': 'VBUS'}, (80, 75), (80, 93, 0)),
    ('R4', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'VBUS', '2': 'LED_BUS'}, (100, 75), (60, 18, 0)),
    ('D2', 'Device:LED', '緑 VBUS', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'LED_BUS'}, (115, 75), (66, 18, 0)),
    # ---- バス：コンデンサー・TVS ----
    ('C1', 'Device:C_Polarized', '470µF 100V', 'Capacitor_THT:CP_Radial_D16.0mm_P7.50mm', {'1': 'VBUS', '2': 'GND'}, (30, 110), (62, 40, 0)),
    ('C2', 'Device:C_Polarized', '470µF 100V', 'Capacitor_THT:CP_Radial_D16.0mm_P7.50mm', {'1': 'VBUS', '2': 'GND'}, (45, 110), (62, 60, 0)),
    ('C3', 'Device:C', '1µF 100V', 'Capacitor_SMD:C_1206_3216Metric', {'1': 'VBUS', '2': 'GND'}, (60, 110), (80, 46, 90)),
    ('D3', 'Device:D_TVS', 'SMCJ58CA', 'Diode_SMD:D_SMC', {'1': 'VBUS', '2': 'GND'}, (80, 110), (82, 62, 90)),
    # ---- 出口（ヒューズ付きの XT60） ----
    ('F1', 'Device:Fuse', '30A ATO', 'Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin', {'1': 'VBUS', '2': 'OUT1'}, (30, 145), (100, 24, 0)),
    ('J4', 'Connector_Generic:Conn_01x02', 'XT60 VESC 左', 'Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', {'1': 'OUT1', '2': 'GND'}, (45, 145), (128, 21, 270)),
    ('R15', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'OUT1', '2': 'LED_O1'}, (60, 145), (112, 33, 0)),
    ('D7', 'Device:LED', '緑 出口 1', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'LED_O1'}, (75, 145), (118, 33, 0)),
    ('F2', 'Device:Fuse', '30A ATO', 'Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin', {'1': 'VBUS', '2': 'OUT2'}, (95, 145), (100, 46, 0)),
    ('J5', 'Connector_Generic:Conn_01x02', 'XT60 VESC 右', 'Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', {'1': 'OUT2', '2': 'GND'}, (110, 145), (128, 43, 270)),
    ('R16', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'OUT2', '2': 'LED_O2'}, (125, 145), (112, 55, 0)),
    ('D8', 'Device:LED', '緑 出口 2', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'LED_O2'}, (140, 145), (118, 55, 0)),
    ('F3', 'Device:Fuse', '15A ミニ', 'Fuse:Fuseholder_Blade_Mini_Keystone_3568', {'1': 'VBUS', '2': 'OUT3'}, (30, 175), (100, 68, 0)),
    ('J6', 'Connector_Generic:Conn_01x02', 'XT60 アーム', 'Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', {'1': 'OUT3', '2': 'GND'}, (45, 175), (128, 65, 270)),
    ('R17', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'OUT3', '2': 'LED_O3'}, (60, 175), (112, 77, 0)),
    ('D9', 'Device:LED', '緑 出口 3', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'LED_O3'}, (75, 175), (118, 77, 0)),
    ('F4', 'Device:Fuse', '10A ミニ', 'Fuse:Fuseholder_Blade_Mini_Keystone_3568', {'1': 'VBUS', '2': 'OUT4'}, (95, 175), (100, 90, 0)),
    ('J7', 'Connector_Generic:Conn_01x02', 'XT60 そのほか', 'Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', {'1': 'OUT4', '2': 'GND'}, (110, 175), (128, 87, 270)),
    ('R18', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'OUT4', '2': 'LED_O4'}, (125, 175), (112, 99, 0)),
    ('D10', 'Device:LED', '緑 出口 4', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'LED_O4'}, (140, 175), (118, 99, 0)),
    # ---- 回生のブレーキ（バスが 57.4 V を超えたら抵抗で熱にする。56.3 V で止める） ----
    ('J8', 'Connector_Generic:Conn_01x02', 'XT60 ブレーキ抵抗へ', 'Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', {'1': 'VBUS', '2': 'BRK_D'}, (190, 40), (12, 100, 90)),
    ('D4', 'Device:D_Schottky', 'STPS10H100（100V 10A）', 'Diode_SMD:D_SMC', {'1': 'VBUS', '2': 'BRK_D'}, (210, 40), (30, 103, 0)),
    ('Q3', 'robot:Q_NMOS_GDS', 'IRLB4030（100V・ロジックレベル）', 'Package_TO_SOT_THT:TO-220-3_Vertical', {'1': 'BRK_G', '2': 'BRK_D', '3': 'GND'}, (230, 40), (24, 112, 0)),
    ('R5', 'Device:R', '10Ω', 'Resistor_SMD:R_0805_2012Metric', {'1': 'BRK_DRV', '2': 'BRK_G'}, (250, 40), (38, 112, 0)),
    ('R6', 'Device:R', '10k', 'Resistor_SMD:R_0805_2012Metric', {'1': 'BRK_G', '2': 'GND'}, (265, 40), (38, 117, 0)),
    ('R12', 'Device:R', '22k', 'Resistor_SMD:R_1206_3216Metric', {'1': 'VBUS', '2': 'LED_BRK'}, (280, 40), (46, 104, 0)),
    ('D5', 'Device:LED', '赤 ブレーキ中', 'LED_SMD:LED_0805_2012Metric', {'1': 'BRK_D', '2': 'LED_BRK'}, (295, 40), (52, 104, 0)),
    ('U1', 'Comparator:LMV331', 'LMV331', 'Package_TO_SOT_SMD:SOT-23-5', {'1': 'VSENSE', '2': 'GND', '3': 'VREF', '4': 'BRK_DRV', '5': '+5V'}, (210, 80), (55, 114, 0)),
    ('R7', 'Device:R', '4.7k', 'Resistor_SMD:R_0805_2012Metric', {'1': '+5V', '2': 'BRK_DRV'}, (235, 80), (48, 118, 0)),
    ('R8', 'Device:R', '220k 1%', 'Resistor_SMD:R_1206_3216Metric', {'1': 'VBUS', '2': 'VSENSE'}, (250, 80), (62, 108, 90)),
    ('R9', 'Device:R', '10k 1%', 'Resistor_SMD:R_0805_2012Metric', {'1': 'VSENSE', '2': 'GND'}, (265, 80), (66, 112, 90)),
    ('C4', 'Device:C', '100nF', 'Capacitor_SMD:C_0805_2012Metric', {'1': 'VSENSE', '2': 'GND'}, (280, 80), (70, 112, 90)),
    ('R10', 'Device:R', '1M', 'Resistor_SMD:R_0805_2012Metric', {'1': 'BRK_DRV', '2': 'VSENSE'}, (295, 80), (60, 118, 0)),
    ('U2', 'Reference_Voltage:TL431DBV', 'TL431（2.495V）', 'Package_TO_SOT_SMD:SOT-23-5', {'3': 'VREF', '4': 'VREF', '5': 'GND'}, (210, 115), (74, 118, 0)),
    ('R11', 'Device:R', '1k', 'Resistor_SMD:R_0805_2012Metric', {'1': '+5V', '2': 'VREF'}, (230, 115), (80, 114, 90)),
    ('C5', 'Device:C', '100nF', 'Capacitor_SMD:C_0805_2012Metric', {'1': '+5V', '2': 'GND'}, (245, 115), (50, 122, 0)),
    # ---- 5 V（市販の降圧モジュールを載せる）・電圧の見張り ----
    ('J9', 'Connector_Generic:Conn_01x04', '5V 降圧モジュールへ（入力 60V 以上の物）', 'Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical', {'1': 'VBUS', '2': 'GND', '3': '+5V', '4': 'GND'}, (190, 155), (88, 118, 0)),
    ('J10', 'Connector_Generic:Conn_01x03', 'ESP32 へ（5V・電圧・GND）', 'Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical', {'1': '+5V', '2': 'VMON', '3': 'GND'}, (215, 155), (105, 118, 0)),
    ('R13', 'Device:R', '220k 1%', 'Resistor_SMD:R_1206_3216Metric', {'1': 'VBUS', '2': 'VMON'}, (235, 155), (96, 108, 90)),
    ('R14', 'Device:R', '12k 1%', 'Resistor_SMD:R_0805_2012Metric', {'1': 'VMON', '2': 'GND'}, (250, 155), (100, 108, 90)),
    ('D6', 'Device:D_Zener', '3.3V', 'Diode_SMD:D_SOD-123', {'1': 'VMON', '2': 'GND'}, (265, 155), (104, 108, 90)),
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
           '\t(title_block\n\t\t(title "48V 電源基板（試作）")\n\t\t(rev "0.1")\n\t\t(company "YamanakaRobotix")\n'
           '\t\t(comment 1 "XT90 入力・逆接続の保護・プリチャージ・ヒューズ付き XT60 × 4・回生のブレーキ")\n\t)',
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
    # 裏は全面 GND
    z = pcbnew.ZONE(b)
    z.SetLayer(pcbnew.B_Cu)
    z.SetNet(nets['GND'])
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(mm(x + 0.5 if x == 0 else x - 0.5), mm(y + 0.5 if y == 0 else y - 0.5))
    z.SetMinThickness(mm(0.25))
    z.SetLocalClearance(mm(0.5))
    b.Add(z)
    # 文字
    t = pcbnew.PCB_TEXT(b)
    t.SetText('power_48v v0.1  48V MAX 60V')
    t.SetPosition(pcbnew.VECTOR2I(mm(70), mm(126)))
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(1.5), mm(1.5)))
    b.Add(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(os.path.join(OUT, f'{NAME}.kicad_pcb'))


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


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    robot_lib()
    used = sch()
    pcb()
    print(f'回路図と基板を作った：{len(PARTS)} 個の部品・{len(used)} 本のネット → {os.path.relpath(OUT)}')

import pcbnew
b = pcbnew.LoadBoard('projects/power_48v/power_48v.kicad_pcb')
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
mm = pcbnew.FromMM
def width(net, layer, p0, p1):
    n, tot = 400, 0
    zs = [z for z in b.Zones() if z.GetNetname().endswith(net) and z.IsOnLayer(layer)]
    L = ((p1[0]-p0[0])**2 + (p1[1]-p0[1])**2) ** 0.5
    for i in range(n):
        x = p0[0] + (p1[0]-p0[0]) * (i + .5) / n; y = p0[1] + (p1[1]-p0[1]) * (i + .5) / n
        if any(z.GetFilledPolysList(layer).Contains(pcbnew.VECTOR2I(mm(x), mm(y))) for z in zs): tot += 1
    return tot * L / n
F, B = pcbnew.F_Cu, pcbnew.B_Cu
DX = -25.0   # gen_power_48v.py の DX と同じ（右の列の位置）
for name, net, lay, p0, p1 in [
    ('VBUS 主スイッチ → まん中 x=10.5', 'VBUS', F, (10.5, 0), (10.5, 18)), ('VBUS x=16', 'VBUS', F, (16, 0), (16, 18)),
    ('VBUS まん中の通り道 y=24（出口 2・3 へ）', 'VBUS', F, (17, 24), (62 + DX, 24)), ('VBUS まん中の通り道 y=45（出口 3 へ）', 'VBUS', F, (17, 45), (62 + DX, 45)),
    ('VBUS → F1 x=', 'VBUS', F, (63 + DX, 0), (63 + DX, 17.5)), ('VBUS → F2 x=', 'VBUS', F, (63 + DX, 26), (63 + DX, 38)), ('VBUS → F3 x=', 'VBUS', F, (61 + DX, 47), (61 + DX, 58)),
    ('BAT+ y=26.7', 'BAT_IN+', F, (0, 26.7), (18, 26.7)),
    ('OUT1 x=', 'OUT1', F, (69.3 + DX, 15), (69.3 + DX, 28)), ('OUT3 x=', 'OUT3', F, (69.6 + DX, 57), (69.6 + DX, 70)),
    ('GND 裏 x=20', 'GND', B, (20, 0), (20, 75)), ('GND 裏 x=40', 'GND', B, (40, 0), (40, 75))]:
    print(f'{name}: {width(net, lay, p0, p1):.1f} mm')

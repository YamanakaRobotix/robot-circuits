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
for name, net, lay, p0, p1 in [
    ('VBUS J2→面 x=10.5', 'VBUS', F, (10.5, 0), (10.5, 18)), ('VBUS x=13', 'VBUS', F, (13, 0), (13, 18)), ('VBUS x=16', 'VBUS', F, (16, 0), (16, 18)), ('VBUS x=18.5', 'VBUS', F, (18.5, 0), (18.5, 18)),
    ('BAT+ y=26.7', 'BAT_IN+', F, (0, 26.7), (18, 26.7)),
    ('BAT- x=10.2', 'BAT_IN-', F, (10.2, 30), (10.2, 49)), ('BAT- y=41', 'BAT_IN-', F, (10, 41), (18.5, 41)), ('BAT- y=34', 'BAT_IN-', F, (10, 34.3), (18.5, 34.3)),
    ('OUT1 x=69.3', 'OUT1', F, (69.3, 15), (69.3, 25)), ('OUT3 x=69.6', 'OUT3', F, (69.6, 57), (69.6, 67)),
    ('VBUS→F1 y=14', 'VBUS', F, (55, 14), (72, 14)), ('VBUS→J8 x=12', 'VBUS', F, (12, 49), (12, 57)), ('VBUS→J8 x=17', 'VBUS', F, (17, 49), (17, 57)),
    ('GND 裏 x=40', 'GND', B, (40, 0), (40, 75)), ('GND 裏 x=20', 'GND', B, (20, 0), (20, 75)), ('GND 裏 x=66', 'GND', B, (66, 0), (66, 75))]:
    print(f'{name}: {width(net, lay, p0, p1):.1f} mm')

import cadquery as cq

H, R_BOT, R_TOP, T_WALL, T_FLOOR = 118.0, 42.0, 68.0, 3.0, 4.5
SLOPE = (R_TOP - R_BOT) / H
TAB_W, TAB_T, TAB_BOT, TAB_TOP, POCKET_D = 70.0, 8.0, 115.0, 172.0, 4.0

def n(w):
    return len(w.solids().vals())

report = []
outer = cq.Workplane("XY").circle(R_BOT).workplane(offset=H).circle(R_TOP).loft(ruled=True)
z_cut = H + 12.0
ri_bot = R_BOT + SLOPE * T_FLOOR - T_WALL
ri_top = R_BOT + SLOPE * z_cut - T_WALL
inner = (cq.Workplane("XY", origin=(0, 0, T_FLOOR)).circle(ri_bot)
         .workplane(offset=z_cut - T_FLOOR).circle(ri_top).loft(ruled=True))
halfspace = cq.Workplane("XY").box(600, 600, 600, centered=(True, True, False)).translate((300, 0, -50))
body = outer.cut(inner).intersect(halfspace)
report.append(("body", n(body)))

R_CORNER = 10.0
c45 = R_CORNER * 0.70710678
tab_prof = (cq.Workplane("YZ")
    .moveTo(-TAB_W / 2, TAB_BOT).lineTo(TAB_W / 2, TAB_BOT)
    .lineTo(TAB_W / 2, TAB_TOP - R_CORNER)
    .threePointArc((TAB_W / 2 - R_CORNER + c45, TAB_TOP - R_CORNER + c45), (TAB_W / 2 - R_CORNER, TAB_TOP))
    .lineTo(-TAB_W / 2 + R_CORNER, TAB_TOP)
    .threePointArc((-TAB_W / 2 + R_CORNER - c45, TAB_TOP - R_CORNER + c45), (-TAB_W / 2, TAB_TOP - R_CORNER))
    .close())
tab = tab_prof.extrude(TAB_T)
report.append(("tab", n(tab)))
body = body.union(tab)
report.append(("body+tab", n(body)))

KEY_Z = 155.0
entry = cq.Workplane("YZ").workplane(offset=-1).center(0, KEY_Z).circle(6.5).extrude(10)
slot = cq.Workplane("XY").box(10, 6.5, 8).translate((4, 0, 151))
pocket = cq.Workplane("YZ").workplane(offset=-1).center(0, KEY_Z).circle(7.5).extrude(POCKET_D + 1)
pocket_slot = cq.Workplane("XY").box(5, 15, 15).translate((1.5, 0, 147.5))
body = body.cut(entry).cut(slot).cut(pocket).cut(pocket_slot)
report.append(("keyhole", n(body)))

for hx, hy in [(18, 0), (13, 16), (13, -16)]:
    body = body.cut(cq.Workplane("XY", origin=(0, 0, -1)).center(hx, hy).circle(2.5).extrude(10))
report.append(("drain", n(body)))

raise RuntimeError(str(report))
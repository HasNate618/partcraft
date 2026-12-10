import cadquery as cq

BASE_T = 6.0

# ---- base plate -------------------------------------------------
base = (
    cq.Workplane("XY")
    .box(130, 95, BASE_T, centered=(True, True, False))
    .edges("|Z").fillet(6.0)
)

# ---- front water tray -------------------------------------------
tray = (
    cq.Workplane("XY")
    .box(100, 30, 14, centered=(True, True, False))
    .edges("|Z").fillet(4.0)
    .translate((0, -27.0, BASE_T))
)

# ---- middle tier (small detail brushes) -------------------------
mid = (
    cq.Workplane("XY")
    .box(110, 26, 34, centered=(True, True, False))
    .edges("|Z").fillet(4.0)
    .translate((0, -0.5, BASE_T))
)

# ---- back tier (large brushes) ----------------------------------
back = (
    cq.Workplane("XY")
    .box(120, 34, 52, centered=(True, True, False))
    .edges("|Z").fillet(5.0)
    .translate((0, 27.0, BASE_T))
)

body = base.union(tray).union(mid).union(back).clean()

# ---- water well in the front tray -------------------------------
well = (
    cq.Workplane("XY")
    .box(88, 20, 14, centered=(True, True, False))
    .translate((0, -27.0, 12.0))
)
body = body.cut(well)

# ---- brush holes (funnel mouthed) -------------------------------
MID_TOP = BASE_T + 34.0
BACK_TOP = BASE_T + 52.0

holes = [(x, 0.0, MID_TOP, 6.5, 28.0) for x in (-45, -30, -15, 0, 15, 30, 45)]
holes += [(-46.0, 27.0, BACK_TOP, 11.0, 40.0),
          (-23.0, 27.0, BACK_TOP, 16.0, 44.0),
          (0.0, 27.0, BACK_TOP, 9.0, 34.0),
          (23.0, 27.0, BACK_TOP, 16.0, 44.0),
          (46.0, 27.0, BACK_TOP, 11.0, 40.0)]

for x, y, top, d, dep in holes:
    r = d / 2.0
    cyl = cq.Solid.makeCylinder(r, dep, cq.Vector(x, y, top - dep), cq.Vector(0, 0, 1))
    cone = cq.Solid.makeCone(r, r + 2.0, 2.0, cq.Vector(x, y, top - 2.0), cq.Vector(0, 0, 1))
    cutter = cq.Workplane("XY").newObject([cyl.fuse(cone)])
    body = body.cut(cutter)

result = body.clean()
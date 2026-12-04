import cadquery as cq

# A 60 x 40 x 20 mm open enclosure with a 1.6 mm wall and a cantilever snap arm on one inner face.
# The arm hangs from the rim, is 1.6 mm thick and 8 mm wide, and carries a 1.2 mm lip standing
# 0.6 mm proud — the shape a lid snaps over, and the shape that breaks when a fillet is too large.
# The shell is cut rather than shelled: OCCT refuses to fuse into an open-top shelled solid.
WALL = 1.6
outer = cq.Workplane("XY").box(60.0, 40.0, 20.0, centered=(True, True, False))
inner = (
    cq.Workplane("XY")
    .box(60.0 - 2 * WALL, 40.0 - 2 * WALL, 20.0, centered=(True, True, False))
    .translate((0.0, 0.0, WALL))
)
shell = outer.cut(inner)
arm = cq.Workplane("XY").box(WALL, 8.0, 15.0, centered=(True, True, False)).translate(
    (30.0 - WALL * 1.375, 0.0, 5.0)
)
lip = cq.Workplane("XY").box(1.2, 8.0, 1.2, centered=(True, True, False)).translate(
    (30.0 - WALL * 2.125, 0.0, 5.0)
)

result = shell.union(arm).union(lip)

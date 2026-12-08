import cadquery as cq

# Two-bolt pipe clamp saddle for 25 mm conduit on a wall.
# Frame: wall = Y=0 plane, pipe axis along X at (Y=33, Z=24).
# Base = vertical back plate + horizontal shelf; saddle block with R13 groove;
# removable strap (half-band + legs + feet) bolted down with two M6 bolts.

# ---- base plate: shelf 80 x 56 x 6, back plate 80 x 6 x 45 ----
shelf = cq.Workplane("XY").box(80, 56, 6, centered=(True, False, False))
back = cq.Workplane("XY").box(80, 6, 45, centered=(True, False, False))
base = shelf.union(back)

# ---- saddle block with strap-leg notch and pipe groove ----
saddle = cq.Workplane("XY").box(40, 32, 18, centered=(True, False, False)).translate((0, 17, 6))
notch = cq.Workplane("XY").box(42, 5, 18.5, centered=(True, False, False)).translate((0, 15, 6))
saddle = saddle.cut(notch)
groove = cq.Workplane("YZ").circle(13).extrude(44).translate((-22, 33, 24))
saddle = saddle.cut(groove)

# ---- strap: half-band R13.5/R17.5, two legs, two feet ----
band_o = cq.Workplane("YZ").circle(17.5).extrude(20).translate((-10, 33, 24))
band_i = cq.Workplane("YZ").circle(13.5).extrude(20).translate((-10, 33, 24))
band = band_o.cut(band_i)
lower = cq.Workplane("XY").box(24, 44, 24, centered=(True, True, False)).translate((0, 33, 0))
band = band.cut(lower)  # keep upper half only

leg_i = cq.Workplane("XY").box(20, 4, 18, centered=(True, False, False)).translate((0, 15.5, 6))
leg_o = cq.Workplane("XY").box(20, 4, 18, centered=(True, False, False)).translate((0, 46.5, 6))
foot_i = cq.Workplane("XY").box(28, 10, 5, centered=(True, False, False)).translate((0, 6.5, 6))
foot_o = cq.Workplane("XY").box(28, 10, 5, centered=(True, False, False)).translate((0, 43.5, 6))
strap = band.union(leg_i).union(leg_o).union(foot_i).union(foot_o)

# ---- clamp bolt holes (6.5 dia) through feet and shelf at Y=11 and Y=49 ----
for y in (11, 49):
    hole = cq.Workplane("XY").circle(3.25).extrude(8).translate((0, y, -1))
    base = base.cut(hole)
    strap = strap.cut(hole)

# ---- wall-screw holes (6 dia) with counterbores in back plate ----
for x in (-30, 30):
    hole = cq.Workplane("XZ").circle(3).extrude(8).translate((x, 7, 38))
    base = base.cut(hole)
    cb = cq.Workplane("XZ").circle(5.5).extrude(3).translate((x, 6, 38))
    base = base.cut(cb)

result = base.union(saddle).union(strap)
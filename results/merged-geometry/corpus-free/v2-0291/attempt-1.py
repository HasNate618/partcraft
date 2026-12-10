import cadquery as cq

W, D, H = 110.0, 80.0, 90.0      # outer width (X), depth (Y), height (Z)
WALL, FLOOR = 2.5, 3.0
R = 40.0                          # saddle arc radius
AXIS_Z = 103.5                    # cylinder axis height -> arc meets top rim at inner wall edge

# ---- outer block, base on Z=0 -------------------------------------------------
body = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))

# ---- hollow interior, open top, closed 3 mm base ------------------------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(W - 2 * WALL, D - 2 * WALL)
    .extrude(H)
)
body = body.cut(cavity)

# ---- saddle top: R40 concave trough running along the width (X) ---------------
# Remove everything above the lower arc of a R40 cylinder whose axis is above the top.
scoop = (
    cq.Workplane("YZ", origin=(-(W / 2 + 10), 0.0, AXIS_Z))
    .circle(R)
    .extrude(W + 20)
)
body = body.cut(scoop)

# ---- small chamfer on the bottom outer edge (print bed contact) ---------------
body = body.faces("<Z").edges().chamfer(0.8)

result = body
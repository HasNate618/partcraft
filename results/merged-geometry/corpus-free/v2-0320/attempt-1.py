import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 110.0   # overall width
D        = 78.0    # basket depth out from the wall
T        = 3.5     # basket wall thickness
BT       = 4.0     # back plate thickness
BACK_H   = 80.0    # back plate height (above floor top)
FT       = 3.5     # floor thickness
H_BACK   = 48.0    # side wall height at the wall
H_FRONT  = 20.0    # side wall / front lip height at the open end
Z0       = -FT     # bottom of floor

# ---------------- back plate ----------------
back = (
    cq.Workplane("XY")
    .box(W, BT, BACK_H + FT, centered=(True, True, False))
    .translate((0, -BT / 2.0, Z0))
    .edges(">Z").edges("|Y").fillet(12.0)
)

# ---------------- floor (overlaps back plate by 1 mm) ----------------
floor = (
    cq.Workplane("XY")
    .box(W, D + 1.0, FT, centered=(True, True, False))
    .translate((0, (D - 1.0) / 2.0, Z0))
)

# ---------------- side walls (profile in YZ, extruded in X) ----------------
def side_wall(x_off):
    return (
        cq.Workplane("YZ")
        .polyline([(-1.0, -1.0), (D, -1.0), (D, H_FRONT), (-1.0, H_BACK)])
        .close()
        .extrude(T)
        .translate((x_off, 0, 0))
    )

side_r = side_wall(W / 2.0 - T)
side_l = side_wall(-W / 2.0)

# ---------------- front lip ----------------
front = (
    cq.Workplane("XY")
    .box(W - 2.0 * T, T, H_FRONT + 1.0, centered=(True, True, False))
    .translate((0, D - T / 2.0, -1.0))
)

body = back.union(floor).union(side_r).union(side_l).union(front)

# ---------------- drainage slots through the floor ----------------
for x in (-40.0, -20.0, 0.0, 20.0, 40.0):
    cutter = cq.Workplane("XY").box(8.0, 62.0, 8.0).translate((x, 39.0, Z0 + 0.5))
    body = body.cut(cutter)

# ---------------- wall mounting holes (through hole + front counterbore) ----
for x in (-40.0, 40.0):
    body = body.cut(
        cq.Workplane("XY").add(
            cq.Solid.makeCylinder(2.25, 9.0, cq.Vector(x, -6.0, 62.0), cq.Vector(0, 1, 0))
        )
    )
    body = body.cut(
        cq.Workplane("XY").add(
            cq.Solid.makeCylinder(4.0, 2.2, cq.Vector(x, -1.7, 62.0), cq.Vector(0, 1, 0))
        )
    )

result = body
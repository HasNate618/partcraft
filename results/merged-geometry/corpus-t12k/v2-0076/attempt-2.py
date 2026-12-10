import cadquery as cq

# ---------------- parameters (mm) ----------------
W      = 70.0   # overall width
H      = 90.0   # overall height
D      = 15.0   # ledge depth, measured from the wall face
T      = 4.0    # wall / back plate / ledge thickness
GRIP_H = 10.0   # side grip height above the ledge top
SLOT_W = 20.0   # cable slot width
HOLE_D = 4.0    # mounting hole diameter

# ---------------- back plate (wall face at Y = 0) ----------------
part = cq.Workplane("XY").box(W, T, H, centered=(True, False, False))

# ---------------- bottom ledge, 15 mm deep from the wall ----------------
part = part.union(
    cq.Workplane("XY").box(W, D, T, centered=(True, False, False))
)

# ---------------- two side grips (4 mm thick, 10 mm tall lips) ----------------
for sx in (-1, 1):
    grip = (
        cq.Workplane("XY")
        .box(T, D - T, GRIP_H)
        .translate((sx * (W - T) / 2.0, T + (D - T) / 2.0, T + GRIP_H / 2.0))
    )
    part = part.union(grip)

# ---------------- soften the top edge of the back plate ----------------
part = part.faces(">Z").edges().fillet(1.5)

# ---------------- 20 mm cable slot at the bottom ----------------
part = part.cut(
    cq.Workplane("XY")
    .box(SLOT_W, D + 4.0, T + 4.0)
    .translate((0.0, D / 2.0, T / 2.0))
)

# ---------------- two 4 mm mounting holes through the back plate ----------------
part = part.cut(
    cq.Workplane("XZ")
    .pushPoints([(-22.0, 78.0), (22.0, 78.0)])
    .circle(HOLE_D / 2.0)
    .extrude(10.0, both=True)
)

result = part
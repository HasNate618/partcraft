import cadquery as cq

# ------------------------------------------------------------------
# Hanging wall planter : 180 W x 70 D x 120 H, open top
# ------------------------------------------------------------------
W, D, H = 180.0, 70.0, 120.0     # overall envelope
T = 3.0                          # wall thickness
FLOOR = 4.0                      # floor thickness
BODY_D = 65.0                    # body depth (front lip adds the last 5 mm)
LIP_H = 15.0                     # front top lip height
LIP_Y = D - BODY_D               # 5 mm forward projection of the lip

# ---------------- outer shell (box + front top lip) ---------------
outer = cq.Workplane("XY").box(W, D, H, centered=False)

# remove the front 5 mm everywhere below the lip -> leaves the lip on top
notch = (
    cq.Workplane("XY")
    .box(W + 2.0, D + 2.0, H - LIP_H + 1.0, centered=False)
    .translate((-1.0, BODY_D, -1.0))
)
outer = outer.cut(notch)

# ---------------- inner cavity ------------------------------------
cavity = (
    cq.Workplane("XY")
    .box(W - 2.0 * T, BODY_D - 2.0 * T, H, centered=False)
    .translate((T, T, FLOOR))
)

part = outer.cut(cavity)

# ---------------- two 6 mm drain holes in the floor ---------------
drains = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints([(45.0, 50.0), (135.0, 50.0)])
    .circle(3.0)
    .extrude(FLOOR + 3.0)
)
part = part.cut(drains)

# ---------------- two 5 mm mounting holes in the back -------------
# 120 mm apart (x = 30 and 150), 20 mm below the rim, through the 3 mm back
screws = (
    cq.Workplane("XY")
    .add(cq.Solid.makeCylinder(2.5, 10.0, cq.Vector(30.0, -2.0, 100.0), cq.Vector(0, 1, 0)))
    .add(cq.Solid.makeCylinder(2.5, 10.0, cq.Vector(150.0, -2.0, 100.0), cq.Vector(0, 1, 0)))
)
part = part.cut(screws)

# ---------------- soft edge on the lip ----------------------------
lip_edge = part.edges(cq.selectors.BoxSelector((-1, D - 0.5, H - 0.5), (W + 1, D + 1, H + 1)))
if lip_edge.size() > 0:
    part = lip_edge.fillet(2.0)

result = part.val()
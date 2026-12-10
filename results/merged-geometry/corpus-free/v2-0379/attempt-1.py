import cadquery as cq

# --- parameters -------------------------------------------------------------
L, W, H      = 130.0, 70.0, 40.0      # overall outside size (mm)
WALL, FLOOR  = 2.0, 2.0               # wall / floor thickness
R_OUT, R_IN  = 4.0, 2.0               # outer / inner vertical corner radii
CHAM         = 1.0                    # chamfer on top edges
NOTCH_R      = 10.0                   # 20 mm dia semicircular notch

# --- outer shell with rounded vertical corners -------------------------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# 1 mm chamfer on all top edges (outer perimeter of the top face)
outer = outer.faces(">Z").edges().chamfer(CHAM)

# --- inner cavity (open top, 2 mm wall, 2 mm floor) --------------------------
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * WALL, W - 2 * WALL, H - FLOOR + 1.0, centered=(True, True, False))
    .translate((0, 0, FLOOR))
    .edges("|Z")
    .fillet(R_IN)
)

body = outer.cut(cavity)

# --- 20 mm semicircular notch in the top of the long front wall --------------
notch = cq.Workplane("XY").add(
    cq.Solid.makeCylinder(
        NOTCH_R, 12.0, cq.Vector(0, -W / 2 - 2.0, H), cq.Vector(0, 1, 0)
    )
)
body = body.cut(notch)

result = body
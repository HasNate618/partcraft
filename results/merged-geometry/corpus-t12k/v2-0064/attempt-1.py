import cadquery as cq

# ---- parameters (mm) ----
L, W, H = 60.0, 30.0, 25.0      # block: length (X), width (Y), height (Z)
SLOT_W, SLOT_D = 10.0, 15.0     # U-slot grips a 10 mm track edge, 15 mm deep
R_NOSE = 10.0                   # plan-view rounding of the 10 mm bumper nose
R_EDGE = 3.0                    # top / bottom rim rounding
HOLE_D = 5.0                    # mounting / clamp bolt hole

# ---- main block ----
body = cq.Workplane("XY").box(L, W, H, centered=(False, True, False))

# soft bumper nose: last 10 mm of the length is rounded in plan
body = body.edges("|Z").filter(lambda e: e.center().x > L - 1.0).fillet(R_NOSE)

# soften top and bottom rims
body = body.faces(">Z").edges().fillet(R_EDGE)
body = body.faces("<Z").edges().fillet(R_EDGE)

# ---- U-slot: opens on the -X end face, 10 wide (Y), 15 deep (X), full height ----
slot = (
    cq.Workplane("XY")
    .box(SLOT_D + 1.0, SLOT_W, H + 2.0, centered=(False, True, False))
    .translate((-1.0, 0.0, -1.0))
)
body = body.cut(slot)

# ---- 5 mm mounting hole, through both jaws, normal to Y ----
hole = (
    cq.Workplane("XZ")
    .center(SLOT_D / 2.0, H / 2.0)
    .circle(HOLE_D / 2.0)
    .extrude(20.0, both=True)
)
body = body.cut(hole)

result = body.solids().val()
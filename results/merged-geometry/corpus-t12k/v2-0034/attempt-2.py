import cadquery as cq

# ---- Floor bike stand: solid weighted V-block for a 25 mm wide wheel ----
L, W, H = 200.0, 80.0, 40.0      # overall envelope
BASE_T = 10.0                    # solid weighted base plate
SLOT_BOTTOM_W = 10.0             # flat floor of the V-slot
CUT_H = 40.0                     # cutter height above the base (45 deg walls)
CUT_FILLET = 3.0                 # round in the V floor

# Solid block = base plate + V body, one piece
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))

# V-slot cutter: trapezoid prism along X, 45 deg walls, widened above the top
hbar = SLOT_BOTTOM_W / 2.0
cutter = (
    cq.Workplane("YZ")
    .polyline([
        (-hbar, BASE_T),
        (hbar, BASE_T),
        (hbar + CUT_H, BASE_T + CUT_H),
        (-(hbar + CUT_H), BASE_T + CUT_H),
    ])
    .close()
    .extrude(L / 2.0 + 2.0, both=True)
    .edges("|X")
    .fillet(CUT_FILLET)
)

stand = body.cut(cutter)

# Round the four vertical corners, chamfer the bottom for good first-layer
stand = stand.edges("|Z").fillet(10.0)
stand = stand.faces(">Z").edges().fillet(1.5)
stand = stand.faces("<Z").edges().chamfer(1.2)

result = stand
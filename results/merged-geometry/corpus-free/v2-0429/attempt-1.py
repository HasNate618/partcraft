import cadquery as cq

# ---------------- parameters (mm) ----------------
DEPTH       = 100.0   # base front-to-back
WIDTH       = 90.0    # side-to-side (along the shelf)
THK         = 6.0     # base plate and upright thickness
HEIGHT      = 140.0   # upright height above the shelf
INNER_X     = DEPTH - THK   # inner (front) face of the upright
BRACE_TOP_Z = 86.0          # top of gusset on the upright
BRACE_TOE_X = 30.0          # where the gusset meets the base
FILLET      = 2.0
PAD_D       = 22.0    # rubber foot pocket diameter
PAD_DEPTH   = 1.6

# ---------------- side profile (XZ) ----------------
profile = [
    (0.0, 0.0),
    (DEPTH, 0.0),
    (DEPTH, HEIGHT),
    (INNER_X, HEIGHT),
    (INNER_X, BRACE_TOP_Z),
    (BRACE_TOE_X, THK),
    (0.0, THK),
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .extrude(WIDTH)
    .translate((0, WIDTH / 2, 0))
)

# soften all longitudinal edges (also helps the first layer / grip)
body = body.edges("|Y").fillet(FILLET)

# ---------------- anti-slip foot pockets in the bottom ----------------
pads = (
    cq.Workplane("XY")
    .pushPoints([(20, -28), (20, 28), (76, -28), (76, 28)])
    .circle(PAD_D / 2)
    .extrude(PAD_DEPTH)
)
body = body.cut(pads)

# ---------------- screw / hook hole through the upright ----------------
hole = (
    cq.Workplane("YZ")
    .center(0, 118)
    .circle(2.5)
    .extrude(DEPTH)
)
body = body.cut(hole)

result = body
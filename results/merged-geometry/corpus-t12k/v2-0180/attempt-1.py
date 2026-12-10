import cadquery as cq

# ---- dimensions (mm) ----
H         = 60.0    # overall height
R_BASE    = 45.0    # 90 mm diameter base
BASE_T    = 4.0     # base slab thickness
BEAD_R    = 3.0     # rim bead radius
R_TOP_OUT = 26.0    # outer radius at rim
R_TOP_IN  = 20.0    # bore radius at rim (34 -> 40 mm mouth)
BEAD_CR   = (R_TOP_OUT + R_TOP_IN) / 2.0
BEAD_CZ   = H - BEAD_R          # bead centre height -> bead top at 60
R_GRIP    = 9.5     # lower bore radius (19 mm -> grips a 20 mm handle)
Z_TAPER_TOP = 42.0  # top of the 15 mm internal taper
Z_TAPER_BOT = 27.0  # bottom of the 15 mm internal taper

SLOT_W = 8.0
SLOT_H = 25.0
SLOT_R_IN = 8.0     # slot floor, cuts into the lower bore for drainage

# ---- revolved body profile (XZ plane: local x = radius, local y = height) ----
prof = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_BASE, 0)
    .lineTo(R_BASE, BASE_T)
    .spline([(38.0, 16.0), (31.0, 34.0), (R_TOP_OUT, BEAD_CZ)], includeCurrent=True)
    .threePointArc((BEAD_CR, H), (R_TOP_IN, BEAD_CZ))      # 3 mm rim bead
    .lineTo(R_TOP_IN, Z_TAPER_TOP)
    .lineTo(R_GRIP, Z_TAPER_BOT)                          # 15 mm grip taper
    .lineTo(R_GRIP, BASE_T)
    .lineTo(0, BASE_T)
    .close()
)
body = prof.revolve(360, (0, 0, 0), (0, 1, 0))

# ---- four drainage slots, from the base up 25 mm ----
length = (R_BASE + 1.0) - SLOT_R_IN
cx = SLOT_R_IN + length / 2.0
slots = None
for ang in (0.0, 90.0, 180.0, 270.0):
    s = (
        cq.Workplane("XY")
        .box(length, SLOT_W, SLOT_H)
        .translate((cx, 0, SLOT_H / 2.0))
        .rotate((0, 0, 0), (0, 0, 1), ang)
    )
    slots = s if slots is None else slots.union(s)

body = body.cut(slots)

# ---- soften every remaining edge ----
body = body.edges().fillet(0.8)

result = body
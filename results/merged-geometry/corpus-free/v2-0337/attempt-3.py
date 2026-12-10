import cadquery as cq

# ---- key dimensions (mm) ----
H       = 62.0   # overall height
R_BOT   = 32.0   # outer radius at base
R_TOP   = 37.0   # outer radius at rim (draft, prints without supports)
WALL    = 3.0    # wall thickness
FLOOR   = 5.0    # floor thickness
TOP_CUT = H + 2.0

# ---- outer drafted body (straight-sided cone) ----
body = (
    cq.Workplane("XY")
    .circle(R_BOT)
    .workplane(offset=H)
    .circle(R_TOP)
    .loft(ruled=True)
)

# round the outer bottom edge so the foot sits cleanly on the bed
body = body.edges("<Z").fillet(3.0)

# ---- inner cavity: matching draft, open top, rounded floor corner ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(R_BOT - WALL)
    .workplane(offset=TOP_CUT - FLOOR)
    .circle(R_TOP - WALL)
    .loft(ruled=True)
)
# round the floor/side transition -> concave round inside the cup after the cut
cavity = cavity.edges("<Z").fillet(3.0)

body = body.cut(cavity)

# ---- soften the rim (outer + inner top edges) ----
body = body.edges(">Z").fillet(1.0)

# ---- rounded coin slot through the upper wall ----
slot = (
    cq.Workplane("XZ", origin=(0, 0, 54.0))
    .slot2D(30.0, 3.2)
    .extrude(60.0, both=True)
)
body = body.cut(slot)

result = body
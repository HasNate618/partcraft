import cadquery as cq
import math

# ---- Potentiometer knob housing (all mm) ----
# Typical panel pot: 6 mm D-shaft, ~15 mm wide body, M3 set screw.
knob_d = 26.0          # outer diameter
knob_h = 22.0          # overall height
cavity_d = 16.5        # pocket for the pot body
cavity_depth = 13.0    # pocket depth from the bottom face
screw_d = 3.2          # M3 set-screw clearance hole
scallop_r = 5.0        # finger scallop cutter radius
n_scallops = 6         # number of grip scallops
scallop_depth = 2.0    # how deep the scallops bite into the rim
groove_w = 1.4         # pointer line width
groove_depth = 1.2     # pointer line engraving depth

# Main body with chamfers (top chamfer eases finger contact, bottom lead-in)
body = cq.Workplane("XY").circle(knob_d / 2).extrude(knob_h)
body = body.edges(">Z").chamfer(1.5)
body = body.edges("<Z").chamfer(0.8)

# Finger-clearance scallops: vertical cylindrical cuts around the rim,
# offset 30 deg from the pointer so the pointer stays on a full land.
r_cut = knob_d / 2 + scallop_r - scallop_depth
for i in range(n_scallops):
    ang = math.radians(30 + i * 360 / n_scallops)
    cx, cy = r_cut * math.cos(ang), r_cut * math.sin(ang)
    cutter = (
        cq.Workplane("XY")
        .center(cx, cy)
        .circle(scallop_r)
        .extrude(knob_h - 4)
        .translate((0, 0, 2))
    )
    body = body.cut(cutter)

# Cavity for the potentiometer body (open at the bottom)
body = body.cut(
    cq.Workplane("XY").circle(cavity_d / 2).extrude(cavity_depth)
)

# Radial M3 set-screw hole into the cavity, at mid-cavity height
body = body.cut(
    cq.Workplane("YZ")
    .workplane(offset=0)
    .center(0, cavity_depth / 2)
    .circle(screw_d / 2)
    .extrude(knob_d)
    .translate((-knob_d / 2, 0, 0))
)

# Pointer line: engraved groove on the top face, radial from centre to rim
pointer = (
    cq.Workplane("XY")
    .center(knob_d / 4, 0)
    .rect(knob_d / 2 + 2, groove_w)
    .extrude(groove_depth + 1)
    .translate((0, 0, knob_h - groove_depth))
)
body = body.cut(pointer)

# Pointer continuation: short vertical notch down the rim so the
# pointer is visible from the side as well as from above
rim_notch = (
    cq.Workplane("XY")
    .center(knob_d / 2, 0)
    .rect(3.0, groove_w)
    .extrude(7.0)
    .translate((0, 0, knob_h - 7.0))
)
body = body.cut(rim_notch)

result = body
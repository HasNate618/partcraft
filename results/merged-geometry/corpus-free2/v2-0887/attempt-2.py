import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
OD        = 60.0    # rim outer diameter
W         = 16.0    # rim width (axial)
HALF      = W / 2.0
HUB_D     = 20.0    # hub outer diameter
HUB_TOP   = 14.0    # hub face (extends 6 mm above the rim face)
BORE_D    = 8.0     # fixed-axle bore
GROOVE_R  = 3.0     # rope groove radius
HOLE_D    = 8.0     # lightening holes
HOLE_PCD  = 19.0
N_HOLES   = 6
Z0        = -HALF   # flat bottom face (print bed)

# ---------------- base body: hub + web/rim -------
body = (
    cq.Workplane("XY").workplane(offset=Z0)
    .circle(HUB_D / 2)
    .extrude(HUB_TOP - Z0)                        # hub: z = -8 .. 14
    .union(
        cq.Workplane("XY").workplane(offset=Z0)
        .circle(OD / 2)
        .extrude(W)                               # rim/web disc: z = -8 .. 8
    )
)

# ---------------- hub-to-web blend (revolved fillet) --------
blend = (
    cq.Workplane("XZ")
    .moveTo(HUB_D / 2, HALF)
    .lineTo(HUB_D / 2, HALF - 2.0)
    .radiusArc((HUB_D / 2 + 2.0, HALF), 2.0)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# ---------------- rope groove (revolved circle) --
groove = (
    cq.Workplane("XZ")
    .moveTo(OD / 2 - 0.2, 0)
    .circle(GROOVE_R)
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# ---------------- axle bore ----------------------
bore = (
    cq.Workplane("XY").workplane(offset=Z0 - 1)
    .circle(BORE_D / 2)
    .extrude(HUB_TOP - Z0 + 2)
)

# ---------------- lightening holes ---------------
pts = [
    (
        HOLE_PCD * math.cos(math.radians(360.0 * i / N_HOLES)),
        HOLE_PCD * math.sin(math.radians(360.0 * i / N_HOLES)),
    )
    for i in range(N_HOLES)
]
holes = (
    cq.Workplane("XY").workplane(offset=Z0 - 1)
    .pushPoints(pts)
    .circle(HOLE_D / 2)
    .extrude(W + 2)
)

# ---------------- combine + details --------------
result = (
    body.union(blend).cut(groove).cut(bore).cut(holes)
    .faces(">Z").edges().chamfer(0.8)             # deburr hub face / bore
)
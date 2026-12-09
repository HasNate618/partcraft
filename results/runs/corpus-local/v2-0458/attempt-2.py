import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W          = 248.0     # overall width (bed-limited to 250)
BASE_FRONT = -40.0     # front of the base ledge
BASE_REAR  = 30.0      # rear of the base plate (stability foot)
BASE_T     = 10.0      # base thickness
PANEL_T    = 5.0       # back panel thickness
TILT       = 20.0      # deg from vertical
TOP_Z      = 200.0     # overall height

CLIP_W   = 25.0        # clip width (X)
CLIP_X   = 85.0        # clip centre offset
CLIP_RO  = 15.0        # clip outer radius  -> 15 mm tall
CLIP_RI  = 7.0         # clip inner radius  -> 8 mm thick
CLIP_CY  = 1.8         # arc centre Y
CLIP_CZ  = 10.0        # arc centre Z (= base top)
CLIP_Z0  = 8.0         # clip embedded this deep into the base

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .box(W, BASE_REAR - BASE_FRONT, BASE_T)
    .translate((0.0, (BASE_REAR + BASE_FRONT) / 2.0, BASE_T / 2.0))
)
try:
    base = base.edges("|Z").fillet(4.0)
except Exception:
    pass
try:
    base = base.faces(">Z").edges().fillet(4.0)
except Exception:
    pass

# ---------------- back panel, 20 deg from vertical ----------------
panel = (
    cq.Workplane("XY")
    .box(W, PANEL_T, 280.0, centered=(True, False, False))
    .edges("|Z").fillet(2.0)
    .rotate((0, 0, 0), (1, 0, 0), -TILT)
    .translate((0, 0, BASE_T))
)

body = base.union(panel).intersect(
    cq.Workplane("XY").box(1200, 1200, TOP_Z).translate((0, 200, TOP_Z / 2.0))
)

# cove where the panel meets the ledge
try:
    body = (
        body.edges("|X")
        .filter(lambda e: 9.0 < e.Center().z < 11.0 and -7.0 < e.Center().y < 8.0)
        .fillet(3.0)
    )
except Exception:
    pass

# round the panel top edge
try:
    body = body.faces(">Z").edges().fillet(2.0)
except Exception:
    pass

# ---------------- curved page clips ----------------
def make_clip(xc):
    outer = (
        cq.Workplane("YZ", origin=(0, CLIP_CY, CLIP_CZ))
        .circle(CLIP_RO)
        .extrude(CLIP_W / 2.0, both=True)
    )
    inner = (
        cq.Workplane("YZ", origin=(0, CLIP_CY, CLIP_CZ))
        .circle(CLIP_RI)
        .extrude(CLIP_W / 2.0, both=True)
    )
    ring = outer.cut(inner)
    ring = ring.cut(
        cq.Workplane("XY").box(300, 300, 300).translate((0, 0, CLIP_Z0 - 150.0))
    )
    ring = ring.cut(
        cq.Workplane("XY").box(300, 300, 300).translate((0, CLIP_CY + 150.0, 16.0))
    )
    return ring.translate((xc, 0, 0))

result = body.union(make_clip(-CLIP_X)).union(make_clip(CLIP_X))
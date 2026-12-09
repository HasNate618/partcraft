import cadquery as cq
import math

# Display stand for a 12" vinyl record, printed base-down.
# The record leans back 15 degrees in a 4 mm slot: rear face against the
# tall back panel, front lower edge guarded by a short lip.

W = 180.0          # overall width
BASE_D = 120.0     # base depth
BASE_T = 8.0       # base thickness
ALPHA = math.radians(15.0)
Y0 = 10.0          # record rear-face bottom point
Z0 = BASE_T
CA, SA = math.cos(ALPHA), math.sin(ALPHA)

def pt(s, n):
    """Point on a plane parallel to the record: s along slope, n along normal."""
    return (Y0 + n * CA - s * SA, Z0 + n * SA + s * CA)

# Base slab with rounded plan corners for stability and a softer look.
base = cq.Workplane("XY").rect(W, BASE_D).extrude(BASE_T)
base = base.edges("|Z").fillet(10)

# Back panel: 8 mm thick, front face on the record rear plane, 145 mm tall.
back_pts = [pt(-10, 0), pt(145, 0), pt(145, -8), pt(-10, -8)]
back = (
    cq.Workplane("YZ")
    .polyline(back_pts)
    .close()
    .extrude(W)
    .translate((-W / 2, 0, 0))
)

# Taper the back panel in front view: full width at the base, slimmer at top.
taper = (
    cq.Workplane("XZ")
    .moveTo(-W / 2, BASE_T)
    .lineTo(W / 2, BASE_T)
    .lineTo(58, 160)
    .lineTo(-58, 160)
    .close()
    .extrude(100, both=True)
)
back = back.intersect(taper)

# Front lip: 8 mm thick, 4 mm in front of the record rear plane, bull-nosed top.
lip = (
    cq.Workplane("YZ")
    .moveTo(*pt(-10, 4))
    .lineTo(*pt(18, 4))
    .threePointArc(pt(22, 8), pt(18, 12))
    .lineTo(*pt(-10, 12))
    .close()
    .extrude(W)
    .translate((-W / 2, 0, 0))
)

result = base.union(back).union(lip)
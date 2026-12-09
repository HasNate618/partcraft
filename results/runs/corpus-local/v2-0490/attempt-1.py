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

# Base slab
base = (
    cq.Workplane("YZ")
    .moveTo(-BASE_D / 2, 0)
    .lineTo(BASE_D / 2, 0)
    .lineTo(BASE_D / 2, BASE_T)
    .lineTo(-BASE_D / 2, BASE_T)
    .close()
    .extrude(W)
    .translate((-W / 2, 0, 0))
)

# Back panel: 8 mm thick, front face on the record rear plane, 145 mm tall.
back_pts = [pt(-10, 0), pt(145, 0), pt(145, -8), pt(-10, -8)]
back = (
    cq.Workplane("YZ")
    .polyline(back_pts)
    .close()
    .extrude(W)
    .translate((-W / 2, 0, 0))
)

# Front lip: 8 mm thick, 4 mm in front of the record rear plane, 22 mm tall.
lip_pts = [pt(-10, 4), pt(22, 4), pt(22, 12), pt(-10, 12)]
lip = (
    cq.Workplane("YZ")
    .polyline(lip_pts)
    .close()
    .extrude(W)
    .translate((-W / 2, 0, 0))
)

result = base.union(back).union(lip)
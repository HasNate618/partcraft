import cadquery as cq
from cadquery.selectors import NearestToPointSelector

# ---------------- dimensions (mm) ----------------
h_total   = 66.0     # overall height
h_body    = 60.0     # where the straight tapered wall ends / funnel starts
r_base    = 30.0     # outer radius at bottom
r_bodytop = 32.6     # outer radius at top of the tapered wall
r_rim_out = 35.0     # outer radius of the flared rim
r_rim_in  = 33.0     # inner radius of the rim opening (rim face = 2.0 wide)
r_funnel  = 30.1     # inner radius at the bottom of the funnel chamfer
floor_t   = 3.0      # floor thickness
r_floor   = 27.5     # inner radius at floor level
wall_out  = 2.5      # nominal wall

# ---------------- revolved cup profile ----------------
profile = [
    (0.0,      0.0),
    (r_base,   0.0),
    (r_bodytop, h_body),
    (r_rim_out, h_total),
    (r_rim_in,  h_total),
    (r_funnel,  h_body),
    (r_floor,   floor_t),
    (0.0,       floor_t),
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---------------- edge blends ----------------
# rounded bottom corner (base ring)
body = body.edges(NearestToPointSelector((r_base, 0, 0.0))).fillet(2.0)
# smooth floor-to-wall blend so shavings don't catch in a corner
body = body.edges(NearestToPointSelector((r_floor, 0, floor_t))).fillet(2.5)
# softened rim edges
body = body.edges(NearestToPointSelector((r_rim_out, 0, h_total))).fillet(0.8)
body = body.edges(NearestToPointSelector((r_rim_in, 0, h_total))).fillet(0.8)

# ---------------- recessed foot (stable desk contact, flat print face) ----------------
foot = cq.Workplane("XY").workplane(offset=-0.5).circle(25.0).extrude(1.7)
body = body.cut(foot)

result = body

print("solids:", len(result.solids()))
print("valid:", result.isValid())
bb = result.val().BoundingBox()
print("bbox: %.2f x %.2f x %.2f" % (bb.xlen, bb.ylen, bb.zlen))
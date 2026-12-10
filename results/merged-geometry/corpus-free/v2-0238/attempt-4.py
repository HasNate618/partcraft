import cadquery as cq
from cadquery.selectors import Selector

# ---------------- dimensions (mm) ----------------
h_total   = 66.0     # overall height
h_body    = 60.0     # top of the tapered wall / start of funnel
r_base    = 30.0     # outer radius at bottom
r_bodytop = 32.6     # outer radius at top of the tapered wall
r_rim_out = 35.0     # outer radius of the flared rim
r_rim_in  = 33.0     # inner radius of the rim opening (rim face 2.0 wide)
r_funnel  = 30.1     # inner radius at bottom of the funnel chamfer
floor_t   = 3.0      # floor thickness
r_floor   = 27.5     # inner radius at floor level


class RingEdge(Selector):
    """Circular edges centred at a given Z, optionally filtered by radius."""

    def __init__(self, z, rmin=-1e9, rmax=1e9, tol=1e-4):
        super().__init__()
        self.z, self.rmin, self.rmax, self.tol = z, rmin, rmax, tol

    def filter(self, objectList):
        out = []
        for e in objectList:
            if abs(e.Center().z - self.z) > self.tol:
                continue
            try:
                r = e.radius()
            except Exception:
                continue
            if self.rmin < r < self.rmax:
                out.append(e)
        return out


# ---------------- revolved cup profile (r, z) ----------------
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

# rounded bottom corner
body = body.edges(RingEdge(0.0)).fillet(2.0)
# smooth floor -> wall blend so shavings do not catch
body = body.edges(RingEdge(floor_t)).fillet(2.5)
# softened rim edges
body = body.edges(RingEdge(h_total, rmin=34.0)).fillet(1.0)
body = body.edges(RingEdge(h_total, rmax=34.0)).fillet(0.8)

# ---------------- recessed foot: stable contact ring, flat print face ----------------
foot = cq.Workplane("XY").workplane(offset=-0.5).circle(25.0).extrude(1.7)
body = body.cut(foot)

result = body

print("solids:", len(result.solids().vals()))
print("valid:", result.val().isValid())
bb = result.val().BoundingBox()
print("bbox: %.2f x %.2f x %.2f" % (bb.xlen, bb.ylen, bb.zlen))
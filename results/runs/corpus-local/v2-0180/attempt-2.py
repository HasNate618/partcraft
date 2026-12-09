import cadquery as cq
from cadquery.selectors import Selector


class PredSelector(Selector):
    """Select shapes whose bounding box / center satisfy a predicate."""

    def __init__(self, pred):
        super().__init__()
        self.pred = pred

    def select(self, objectList):
        return [o for o in objectList if self.pred(o.BoundingBox(), o.Center())]


def pick_edges(wp, pred):
    return wp.edges(PredSelector(pred))


def fillet_pt(profile, pt, r):
    """Round a profile vertex by 2D fillet (robust, done before revolve)."""
    sel = profile.vertices(cq.selectors.NearestToPointSelector((pt[0], 0.0, pt[1])))
    return sel.fillet2D(r, sel)


# ---------------- parameters (mm) ----------------
R_BASE = 45.0      # 90 mm diameter base plate
BASE_T = 4.0       # plate thickness
H = 60.0           # overall height
R_BODY_BOT = 30.0  # body outer radius where it leaves the plinth
R_TOP = 23.0       # outer radius at the rim
BORE_MOUTH = 16.0  # interior mouth radius (32 mm)
SEAT_R = 10.0      # 20 mm grip seat at the floor
TAPER_H = 15.0     # length of the internal gripping taper
SLOT_W = 8.0
SLOT_H = 25.0

# ---------------- closed cross section (revolved about Z) ----------------
prof_pts = [
    (0.0, 0.0),
    (R_BASE, 0.0),
    (R_BASE, BASE_T),
    (R_BODY_BOT, BASE_T),
    (R_TOP, H),
    (BORE_MOUTH, H),
    (BORE_MOUTH, BASE_T + TAPER_H),
    (SEAT_R, BASE_T),
    (0.0, BASE_T),
]
prof = cq.Workplane("XZ").polyline(prof_pts).close()

# rounded rim bead (3 mm radius on both rim edges)
prof = fillet_pt(prof, (R_TOP, H), 3.0)
prof = fillet_pt(prof, (BORE_MOUTH, H), 3.0)
# plinth edges
prof = fillet_pt(prof, (R_BASE, 0.0), 2.0)
prof = fillet_pt(prof, (R_BASE, BASE_T), 1.5)
# concave shoulder where the conical body leaves the plinth
prof = fillet_pt(prof, (R_BODY_BOT, BASE_T), 4.0)
# floor-to-taper junction and bore-to-taper junction
prof = fillet_pt(prof, (SEAT_R, BASE_T), 3.0)
prof = fillet_pt(prof, (BORE_MOUTH, BASE_T + TAPER_H), 3.0)

body = prof.revolve(360, (0, 0, 0), (0, 0, 1))

# ---------------- four drainage slots, base up 25 mm ----------------
for i in range(4):
    cutter = (
        cq.Workplane("XY")
        .box(46.0, SLOT_W, SLOT_H + 2.0, centered=(False, True, False))
        .translate((4.0, 0.0, -2.0))
        .rotate((0, 0, 0), (0, 0, 1), 90.0 * i)
    )
    body = body.cut(cutter)

# ---------------- fillet the slot edges ----------------
half = SLOT_W / 2.0
tol = 0.8
xmax_outer = 46.0


def slot_edge(bb, c):
    if bb.zmax > SLOT_H + 1.0 or bb.zmin < -1.0:
        return False
    slabs = [
        (bb.xmin > 4.0 - tol, bb.xmax < xmax_outer, bb.ymin > -half - tol, bb.ymax < half + tol),
        (bb.xmax < -4.0 + tol, bb.xmin > -xmax_outer, bb.ymin > -half - tol, bb.ymax < half + tol),
        (bb.ymin > 4.0 - tol, bb.ymax < xmax_outer, bb.xmin > -half - tol, bb.xmax < half + tol),
        (bb.ymax < -4.0 + tol, bb.ymin > -xmax_outer, bb.xmin > -half - tol, bb.xmax < half + tol),
    ]
    return any(all(s) for s in slabs)


body = pick_edges(body, slot_edge).fillet(1.5)

result = body

bb = result.val().BoundingBox()
print(f"bbox: {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f}")
print(f"volume: {result.val().Volume():.1f} mm^3")
print(f"solids: {len(result.solids().vals())}")
print(f"valid: {result.val().isValid()}")
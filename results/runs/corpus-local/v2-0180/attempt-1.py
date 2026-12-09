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

# ---------------- outer shell ----------------
outer_pts = [
    (0, 0),
    (R_BASE, 0),
    (R_BASE, BASE_T),
    (R_BODY_BOT, BASE_T),
    (R_TOP, H),
    (0, H),
]
body = (
    cq.Workplane("XZ")
    .polyline(outer_pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# ---------------- interior (tapered grip bore) ----------------
bore_pts = [
    (0, BASE_T),
    (SEAT_R, BASE_T),
    (BORE_MOUTH, BASE_T + TAPER_H),
    (BORE_MOUTH, H + 2),
    (0, H + 2),
]
bore = (
    cq.Workplane("XZ")
    .polyline(bore_pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)
body = body.cut(bore)

# ---------------- fillets: plate edges ----------------
# bottom outer edge of the plate (circle at z=0, r=R_BASE)
body = pick_edges(
    body,
    lambda bb, c: abs(bb.zmin) < 1e-6 and abs(bb.zmax) < 1e-6 and bb.xmax > R_BASE - 1,
).fillet(2.0)

# top outer edge of the plate (circle at z=BASE_T, r=R_BASE)
body = pick_edges(
    body,
    lambda bb, c: abs(bb.zmin - BASE_T) < 1e-6
    and abs(bb.zmax - BASE_T) < 1e-6
    and bb.xmax > R_BASE - 1,
).fillet(1.5)

# concave junction where the conical body leaves the plinth (r=R_BODY_BOT, z=BASE_T)
body = pick_edges(
    body,
    lambda bb, c: abs(bb.zmin - BASE_T) < 1e-6
    and abs(bb.zmax - BASE_T) < 1e-6
    and abs(bb.xmax - R_BODY_BOT) < 1e-3,
).fillet(4.0)

# ---------------- fillets: interior ----------------
# concave corner where the taper meets the floor
body = pick_edges(
    body,
    lambda bb, c: abs(bb.zmin - BASE_T) < 1e-6
    and abs(bb.zmax - BASE_T) < 1e-6
    and abs(bb.xmax - SEAT_R) < 1e-3,
).fillet(3.0)

# ---------------- rim bead (3 mm round) ----------------
n_edges = len(body.edges().vals())
body = pick_edges(
    body,
    lambda bb, c: bb.zmin > H - 0.5,
).fillet(3.0)

# ---------------- drainage slots ----------------
for i in range(4):
    cutter = (
        cq.Workplane("XY")
        .box(60.0, SLOT_W, SLOT_H + 4.0, centered=(False, True, False))
        .translate((0, 0, -2.0))
        .rotate((0, 0, 0), (0, 0, 1), 90.0 * i)
    )
    body = body.cut(cutter)

# fillet the slot edges
body = pick_edges(
    body,
    lambda bb, c: (bb.zmin < SLOT_H + 1.0)
    and (abs(c.x) < 1.0 or abs(c.y) < 1.0)
    and (abs(c.x) > 1.0 or abs(c.y) > 1.0),
).fillet(1.5)

result = body

bbox = result.val().BoundingBox()
print(f"bbox: {bbox.xlen:.2f} x {bbox.ylen:.2f} x {bbox.zlen:.2f}")
print(f"volume: {result.val().Volume():.1f} mm^3")
print(f"solids: {len(result.solids().vals())}")
print(f"isValid: {result.val().isValid()}")
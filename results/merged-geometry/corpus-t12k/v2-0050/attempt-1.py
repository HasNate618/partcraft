import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H, TIP = 160.0, 60.0, 45.0, 6.0        # overall length / width / rear height / tip height
CAV_L, CAV_W, CAV_D, CAV_X0 = 30.0, 44.0, 30.0, 18.0   # ballast cavity: open at the bottom face
SLOT_W, SLOT_D, SLOT_X0 = 10.0, 4.0, 130.0   # rubber-grip slot in the bottom face
HOLE_D, HOLE_X, HOLE_Z = 12.0, 9.0, 31.0     # lanyard hole, through the width

# ---------------- main wedge body ----------------
prof = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, TIP), (0, H)])
    .close()
)
# soften the rear-top corner and the tip corner (2D so it can never fail on solids)
try:
    prof = prof.vertices(cq.selectors.NearestToPointSelector((0, 0, H))).fillet(6.0)
    prof = prof.vertices(cq.selectors.NearestToPointSelector((L, 0, TIP))).fillet(2.0)
except Exception:
    pass

body = prof.extrude(W / 2, both=True)

# ---------------- 30 mm deep ballast cavity, open to the underside / rear -------
cav = (
    cq.Workplane("XY")
    .box(CAV_L, CAV_W, CAV_D + 10.0, centered=False)
    .translate((CAV_X0, -CAV_W / 2, -10.0))
)

# ---------------- 10 mm rubber-grip slot across the base ----------------
slot = (
    cq.Workplane("XY")
    .box(SLOT_W, W + 10.0, SLOT_D * 2.0, centered=False)
    .translate((SLOT_X0, -(W + 10.0) / 2, -SLOT_D))
)

# ---------------- 12 mm lanyard hole, through the width ----------------
hole = (
    cq.Workplane("XZ")
    .moveTo(HOLE_X, HOLE_Z)
    .circle(HOLE_D / 2.0)
    .extrude(W, both=True)
)

result = body.cut(cav).cut(slot).cut(hole)

if isinstance(result.val(), cq.Compound):
    solids = result.solids().vals()
    result = solids[0] if len(solids) == 1 else result
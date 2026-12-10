import cadquery as cq
from cadquery.selectors import BoxSelector, Selector

# ---------------- nominal dimensions (mm) ----------------
W, D, H = 500.0, 220.0, 90.0   # overall width (X) / depth (Y) / height (Z)
T = 6.0                        # top plate and side panel thickness
R = 3.0                        # fillet on all outer edges
R_BOT = 1.5                    # fillet on the bed-contacting bottom edges
HOLE_D = 40.0                  # cable hole diameter
HOLE_INSET = 35.0              # cable hole centre distance from the back edge
R_HOLE = 2.0                   # cable hole rim fillet

back_y = -D / 2.0
hole_y = back_y + HOLE_INSET

# ---------------- 6 mm top plate at the top of the 90 mm envelope ----------------
body = (
    cq.Workplane("XY")
    .box(W, D, T, centered=(True, True, False))
    .translate((0, 0, H - T))
)

# ---------------- two solid 6 mm side panels, full 90 mm tall ----------------
for sx in (-1.0, 1.0):
    body = body.union(
        cq.Workplane("XY")
        .box(T, D, H, centered=(True, True, False))
        .translate((sx * (W - T) / 2.0, 0, 0))
    )
body = body.clean()


def _vert_corner(c, lo):
    """True for the vertical corner edge whose centre sits at |x| = lo."""
    return (
        lo < abs(c.x) < lo + 2.0
        and abs(c.y) > D / 2.0 - 0.5
        and c.z < H - 10.0
    )


class InnerEdges(Selector):
    """Underside rim (concave) + the vertical edges of the tunnel's inner corners."""

    def filter(self, objectList):
        return [
            e
            for e in objectList
            if abs(e.Center().z - (H - T)) < 0.3
            or _vert_corner(e.Center(), W / 2.0 - T - 0.5)
        ]


class OuterEdges(Selector):
    """Top face border + the vertical outer corner edges."""

    def filter(self, objectList):
        return [
            e
            for e in objectList
            if e.Center().z > H - 1.5 or _vert_corner(e.Center(), W / 2.0 - 0.5)
        ]


# stage A: inner (concave) edges - every edge meeting at those vertices at once
body = body.edges(InnerEdges()).fillet(R)

# stage B: outer (convex) edges
body = body.edges(OuterEdges()).fillet(R)

# stage C: bed-contacting bottom edges get a small fillet (flat feet for printing)
body = body.edges(BoxSelector((-W, -D, -1.0), (W, D, 0.5))).fillet(R_BOT)

# ---------------- 40 mm cable hole through the top plate, back centre ----------------
body = body.cut(
    cq.Workplane("XY").center(0, hole_y).circle(HOLE_D / 2.0).extrude(H)
)

# ---------------- soften the cable hole rims ----------------
body = body.edges(
    BoxSelector((-25.0, hole_y - 25.0, H - T - 5.0), (25.0, hole_y + 25.0, H + 5.0))
).fillet(R_HOLE)

result = body
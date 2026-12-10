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


class ConvexEdges(Selector):
    """Outer (convex) edges: top face boundary + the vertical corner edges."""

    def filter(self, objectList):
        out = []
        for e in objectList:
            c = e.Center()
            if c.z > H - 1.5:                                    # top face border
                out.append(e)
            elif abs(c.x) > 243.5 and abs(c.y) > 109.5 and c.z < H - 10.0:
                out.append(e)                                    # vertical corners
        return out


# stage 1: concave edges where the top plate meets the side panels / front faces
body = body.edges(
    BoxSelector((-W, -D, H - T - 0.2), (W, D, H - T + 0.2))
).fillet(R)

# stage 2: convex outer edges
body = body.edges(ConvexEdges()).fillet(R)

# stage 3: bed-contacting bottom edges get a small fillet (flat feet for printing)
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
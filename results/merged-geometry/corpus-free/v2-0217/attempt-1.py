import cadquery as cq

R_FOOT = 45.0     # radius of the flat base / foot
R_OUT = 80.0      # rim outer radius
R_RIM_IN = 74.0   # rim inner radius
H = 42.0          # overall height
Z_FLOOR = 10.0    # dish floor height at the axis


class RingEdge(cq.selectors.Selector):
    """Select full circular edges lying at height z with extremal radius r."""

    def __init__(self, z, r, tol=0.4):
        super().__init__()
        self.z = z
        self.r = r
        self.tol = tol

    def filter(self, objectlist):
        picked = []
        for e in objectlist:
            try:
                bb = e.BoundingBox()
            except Exception:
                continue
            if (abs(bb.zmin - self.z) < self.tol and abs(bb.zmax - self.z) < self.tol
                    and abs(bb.xmax - self.r) < self.tol
                    and abs(bb.xmin + self.r) < self.tol
                    and abs(bb.ymax - self.r) < self.tol
                    and abs(bb.ymin + self.r) < self.tol):
                picked.append(e)
        return picked


# ---- outer body: flat foot, straight flared outside skirt, flat top ----
body = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_FOOT, 0)
    .lineTo(R_OUT, H)
    .lineTo(0, H)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---- dished inner cavity (shallow spherical cap, whisker friendly) ----
dish = (
    cq.Workplane("XZ")
    .moveTo(0, H + 10)
    .lineTo(0, Z_FLOOR)
    .threePointArc((32, 13.0), (R_RIM_IN, H))
    .lineTo(R_RIM_IN, H + 10)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

bowl = body.cut(dish)

# ---- soften the edges ----
bowl = bowl.edges(RingEdge(H, R_OUT)).fillet(3.0)
bowl = bowl.edges(RingEdge(H, R_RIM_IN)).fillet(2.0)
bowl = bowl.edges(RingEdge(0.0, R_FOOT)).fillet(1.5)


# ---- anti-slide grip grooves in the base (take 4 mm silicone cord) ----
def groove(r0, r1, depth=3.0):
    return (
        cq.Workplane("XZ")
        .moveTo(r0, -1.0)
        .lineTo(r1, -1.0)
        .lineTo(r1, depth)
        .lineTo(r0, depth)
        .close()
        .revolve(360, (0, 0, 0), (0, 1, 0))
    )


bowl = bowl.cut(groove(18.0, 24.0)).cut(groove(30.0, 36.0))

result = bowl
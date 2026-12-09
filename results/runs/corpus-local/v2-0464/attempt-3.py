import cadquery as cq

W, H, T, R = 350.0, 250.0, 6.0, 4.0


def near(v, target, tol=0.05):
    return abs(v - target) < tol


class EdgeFilter(cq.selectors.Selector):
    """Select edges by an arbitrary predicate on the edge itself."""

    def __init__(self, pred):
        super().__init__()
        self.pred = pred

    def filter(self, objectList):
        return [o for o in objectList if self.pred(o)]


def blk(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))


def fillet_at(wp, pred, r):
    edges = [e for e in wp.edges().vals() if pred(e.Center())]
    if not edges:
        return wp
    return wp.edges(EdgeFilter(lambda e: e in edges)).fillet(r)


# --- individual features (all prisms standing on the 6 mm face plate) ---
plate = blk(0, 0, 0, W, H, T)

# bottom ledge: 30 mm deep (forward), 15 mm tall, full width
ledge = fillet_at(blk(0, 0, T, W, 15, 30),
                  lambda c: near(c.z, T + 30), R)

# top lip: 20 mm deep, 15 mm tall, full width
toplip = fillet_at(blk(0, H - 15, T, W, 15, 20),
                   lambda c: near(c.z, T + 20), R)

# side arms: 5 mm thick, 40 mm long, standing 40 mm off the face
arm_l = fillet_at(blk(0, 0, T, 5, 40, 40),
                  lambda c: near(c.z, T + 40), 2.0)
arm_r = fillet_at(blk(W - 5, 0, T, 5, 40, 40),
                  lambda c: near(c.z, T + 40), 2.0)

# 12 mm page lips on the inboard side of each arm
lip_l = fillet_at(blk(5, 0, T, 12, 40, 12),
                  lambda c: near(c.z, T + 12) and not near(c.x, 5), R)
lip_r = fillet_at(blk(W - 17, 0, T, 12, 40, 12),
                  lambda c: near(c.z, T + 12) and not near(c.x, W - 5), R)

solid = plate
for s in (ledge, toplip, arm_l, arm_r, lip_l, lip_r):
    solid = solid.union(s)

result = solid.val()
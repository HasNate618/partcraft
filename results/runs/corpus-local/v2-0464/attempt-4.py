import cadquery as cq

# ---------------------------------------------------------------------------
# Music stand desk - fully parametric, nominal (as-specified) dimensions.
# The 350 x 250 mm desk does not fit the 250 x 210 mm build plate, so the
# whole part is uniformly scaled by S for printing (S = 1.0 -> full size).
# ---------------------------------------------------------------------------
S = 0.70

W = 350.0 * S          # width
H = 250.0 * S          # height of the face
T = 6.0 * S            # face thickness
LEDGE_D, LEDGE_H = 30.0 * S, 15.0 * S     # bottom ledge depth / height
TOP_D, TOP_H = 20.0 * S, 15.0 * S         # top lip depth / height
ARM_T, ARM_L, ARM_OUT = 5.0 * S, 40.0 * S, 40.0 * S   # side arm
LIP_W, LIP_H = 12.0 * S, 12.0 * S         # sheet-music lips
R = 4.0 * S                               # main fillet radius
R_ARM = 1.6 * (S * 5.0 / 5.0)             # smaller radius, 5 mm thin arms


def near(v, target, tol=0.05):
    return abs(v - target) < tol


class EdgeFilter(cq.selectors.Selector):
    """Select edges with an arbitrary predicate (edge passed in)."""

    def __init__(self, pred):
        super().__init__()
        self.pred = pred

    def filter(self, objectList):
        return [o for o in objectList if self.pred(o)]


def blk(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))


def fillet_where(wp, pred, r):
    keep = [e for e in wp.edges().vals() if pred(e.Center())]
    if not keep:
        return wp
    return wp.edges(EdgeFilter(lambda e: e in keep)).fillet(r)


# --- features, all prisms standing on the flat face plate (print orientation) ---
plate = blk(0, 0, 0, W, H, T)

# bottom ledge: full width, 30 mm deep, 15 mm tall - carries the sheet music
ledge = fillet_where(blk(0, 0, T, W, LEDGE_H, LEDGE_D),
                     lambda c: near(c.z, T + LEDGE_D), R)

# top lip: full width, 20 mm deep, 15 mm tall
toplip = fillet_where(blk(0, H - TOP_H, T, W, TOP_H, TOP_D),
                      lambda c: near(c.z, T + TOP_D), R)

# side arms: 5 mm thick, 40 mm long, standing 40 mm off the face
arm_l = fillet_where(blk(0, 0, T, ARM_T, ARM_L, ARM_OUT),
                     lambda c: near(c.z, T + ARM_OUT), R_ARM)
arm_r = fillet_where(blk(W - ARM_T, 0, T, ARM_T, ARM_L, ARM_OUT),
                     lambda c: near(c.z, T + ARM_OUT), R_ARM)

# 12 mm lips inboard of each arm - keep the music on the ledge
lip_l = fillet_where(blk(ARM_T, 0, T, LIP_W, ARM_L, LIP_H),
                     lambda c: near(c.z, T + LIP_H) and not near(c.x, ARM_T), R)
lip_r = fillet_where(blk(W - ARM_T - LIP_W, 0, T, LIP_W, ARM_L, LIP_H),
                     lambda c: near(c.z, T + LIP_H) and not near(c.x, W - ARM_T), R)

solid = plate
for s in (ledge, toplip, arm_l, arm_r, lip_l, lip_r):
    solid = solid.union(s)

result = solid.val()
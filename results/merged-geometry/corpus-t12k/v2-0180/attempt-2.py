import cadquery as cq
import math
from cadquery.occ_impl.shapes import Vector

# ---------------- parameters (mm)
BASE_R   = 45.0          # 90 mm flange
BASE_T   = 4.0
H        = 60.0
BEAD_R   = 3.0
Z_BEAD   = H - BEAD_R          # 57
BORE_TOP = 10.3                # 20.6 mm bore at the rim
GRIP_R   = 9.1                 # 18.2 mm bore 15 mm lower (wedge for 20 mm handle)
Z_GRIP   = Z_BEAD - 15.0       # 42
BODY_TOP = BORE_TOP + 2.0 * BEAD_R   # 16.3
BODY_BOT = 18.0
SLOT_W   = 8.0
SLOT_H   = 25.0
SLOT_X0  = -2.0
SLOT_X1  = 25.0

# ---------------- revolve the annular wall cross-section (flange + tapered tube + rolled rim)
body = (
    cq.Workplane("XZ")
    .moveTo(GRIP_R, 0)
    .lineTo(BASE_R, 0)
    .lineTo(BASE_R, BASE_T)
    .lineTo(BODY_BOT, BASE_T)
    .lineTo(BODY_TOP, Z_BEAD)
    .threePointArc((BORE_TOP + BEAD_R, H), (BORE_TOP, Z_BEAD))
    .lineTo(GRIP_R, Z_GRIP)
    .lineTo(GRIP_R, 0)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# ---------------- selector helpers
class Band(cq.Selector):
    """Select edge(s) lying within a z-band at a given radius."""
    def __init__(self, z0, z1, r0, r1):
        self.z0, self.z1, self.r0, self.r1 = z0, z1, r0, r1

    def filter(self, objectList):
        out = []
        for e in objectList:
            b = e.BoundingBox()
            if b.zmin < self.z0 - 1e-4 or b.zmax > self.z1 + 1e-4:
                continue
            r = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
            if self.r0 - 1e-3 <= r <= self.r1 + 1e-3:
                out.append(e)
        return out

def do_fillet(wp, sel, radius):
    e = wp.edges(sel)
    if len(e.vals()) == 0:
        return wp
    return e.fillet(radius)

# ---------------- fillets on the clean revolved edges
body = do_fillet(body, Band(-0.01, 0.01, BASE_R - 0.1, BASE_R + 0.1), 1.5)          # flange bottom rim
body = do_fillet(body, Band(BASE_T - 0.01, BASE_T + 0.01, BASE_R - 0.1, BASE_R + 0.1), 1.5)  # flange top rim
body = do_fillet(body, Band(BASE_T - 0.01, BASE_T + 0.01, BODY_BOT - 0.1, BODY_BOT + 0.1), 3.0)  # tube/plate blend
body = do_fillet(body, Band(-0.01, 0.01, GRIP_R - 0.1, GRIP_R + 0.1), 1.0)          # bore bottom edge

# ---------------- four 8 mm drainage slots, from the base up 25 mm
base_cut = (
    cq.Workplane("XY")
    .box(SLOT_X1 - SLOT_X0, SLOT_W, SLOT_H)
    .translate(((SLOT_X1 + SLOT_X0) / 2.0, 0.0, SLOT_H / 2.0))
)
cutter = base_cut
for i in (1, 2, 3):
    cutter = cutter.union(base_cut.rotate((0, 0, 0), (0, 0, 1), 90 * i))
body = body.cut(cutter)

# ---------------- soften the slot edges
class SlotEdges(cq.Selector):
    def filter(self, objectList):
        out = []
        for e in objectList:
            c = e.Center()
            r = math.hypot(c.x, c.y)
            a = math.atan2(c.y, c.x) % (math.pi / 2.0)
            u = r * math.cos(a)
            v = r * math.sin(a)
            if -0.6 <= c.z <= SLOT_H + 0.6 and v < SLOT_W / 2.0 + 0.6 and u > -4.0:
                out.append(e)
        return out

try:
    sel = body.edges(SlotEdges())
    if len(sel.vals()) > 0:
        cand = sel.fillet(0.8)
        if cand.val().isValid() and len(cand.val().Solids()) == 1:
            body = cand
except Exception:
    pass

result = body
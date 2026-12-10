import cadquery as cq

# ---------------- dimensions (mm) ----------------
R_OUT        = 47.5      # 95 mm outer diameter
BASE_T       = 6.0       # base thickness
RIM_H        = 4.0       # rim height above the base
RIM_W        = 3.0       # rim wall width
R_RIM_IN     = R_OUT - RIM_W        # 44.5
RECESS_T     = 1.0       # underside relief so it sits flat on the table
RECESS_R     = R_RIM_IN  # leaves a 3 mm wide contact ring
GROOVE_DIA   = 70.0      # drainage groove centreline diameter
GROOVE_W     = 2.0       # groove width
GROOVE_DEPTH = 2.0       # groove depth
GROOVE_R     = GROOVE_DIA / 2.0     # 35.0
TOP_Z        = BASE_T + RIM_H       # 10.0

class circ(cq.Selector):
    """Select full circular edges located at height z with radius rad."""

    def __init__(self, z=None, rad=None, tol=0.1):
        self.z = z
        self.rad = rad
        self.tol = tol

    def filter(self, objectList):
        out = []
        for e in objectList:
            bb = e.BoundingBox()
            if self.z is not None and abs((bb.zmin + bb.zmax) / 2.0 - self.z) > self.tol:
                continue
            if self.rad is not None and abs((bb.xmax - bb.xmin) / 2.0 - self.rad) > self.tol:
                continue
            out.append(e)
        return out

# ---- blank: full disc, then hollow out above the base to leave the rim ----
part = cq.Workplane("XY").circle(R_OUT).extrude(TOP_Z)
part = part.cut(
    cq.Workplane("XY").workplane(offset=BASE_T)
      .circle(R_RIM_IN).extrude(RIM_H + 1.0)
)

# ---- 1 mm underside relief -> flat 3 mm contact ring at the outside ----
part = part.cut(
    cq.Workplane("XY").workplane(offset=-1.0)
      .circle(RECESS_R).extrude(RECESS_T + 1.0)
)

# ---- 2 mm wide x 2 mm deep drainage ring groove at Ø70 ----
part = part.cut(
    cq.Workplane("XY").workplane(offset=BASE_T - GROOVE_DEPTH)
      .circle(GROOVE_R + GROOVE_W / 2.0)
      .circle(GROOVE_R - GROOVE_W / 2.0)
      .extrude(GROOVE_DEPTH + 1.0)
)

# ---- soften every edge (no sharp edges anywhere) ----
part = part.edges(circ(z=TOP_Z)).fillet(1.0)                      # rim top
part = part.edges(circ(z=BASE_T, rad=R_RIM_IN)).fillet(1.5)       # rim root / base
part = part.edges(circ(z=0.0, rad=R_OUT)).fillet(1.0)             # bottom outer edge
part = part.edges(circ(z=0.0, rad=RECESS_R)).fillet(0.6)          # relief mouth
part = part.edges(circ(z=RECESS_T, rad=RECESS_R)).fillet(0.3)     # relief roof
part = part.edges(circ(z=BASE_T, rad=GROOVE_R + GROOVE_W / 2.0)).fillet(0.5)
part = part.edges(circ(z=BASE_T, rad=GROOVE_R - GROOVE_W / 2.0)).fillet(0.5)
part = part.edges(circ(z=BASE_T - GROOVE_DEPTH, rad=GROOVE_R + GROOVE_W / 2.0)).fillet(0.5)
part = part.edges(circ(z=BASE_T - GROOVE_DEPTH, rad=GROOVE_R - GROOVE_W / 2.0)).fillet(0.5)

result = part
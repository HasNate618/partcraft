import cadquery as cq

# --- parameters (mm) ---
OD = 30.0        # outer diameter
BORE = 20.2      # bore for a 20 mm axle (clearance fit)
THICK = 8.0      # axial thickness (spacer length between bearings)
CHAM = 1.0       # chamfer on both faces

# --- base ring: annulus extruded to thickness ---
result = (
    cq.Workplane("XY")
    .circle(OD / 2.0)
    .circle(BORE / 2.0)
    .extrude(THICK)
)

# --- 1 mm chamfer on the bore edge of BOTH faces ---
# (eases sliding over the axle and avoids a sharp burr against the shaft)
class BoreEdges(cq.selectors.Selector):
    """Pick the circular edges that bound the bore."""

    def filter(self, objectList):
        picked = []
        for e in objectList:
            try:
                if e.geomType() == "CIRCLE" and abs(e.radius() - BORE / 2.0) < 1e-4:
                    picked.append(e)
            except Exception:
                continue
        return picked


result = result.edges(BoreEdges()).chamfer(CHAM)
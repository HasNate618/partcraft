import math
import cadquery as cq

# ---------------- parameters (mm) ----------------
R_FLANGE = 30.0          # 60 mm diameter round mounting flange
T_FLANGE = 4.0           # flange thickness
R_STEM   = 10.0          # stem / neck radius  (20 mm diameter)
H_STEM   = 3.0           # 3 mm tall stem
R_DOME   = 25.0          # 50 mm diameter dome
Z_DOME   = T_FLANGE + H_STEM      # dome springing line  (z = 7)
Z_APEX   = Z_DOME + R_DOME        # dome apex            (z = 32)

BC_R     = 24.0          # screw holes on a 48 mm bolt circle
HOLE_R   = 2.1           # 4.2 mm through hole (M4 clearance)
CSK_R    = 4.2           # 8.4 mm countersink for an M4 flat head
CSK_H    = CSK_R - HOLE_R         # -> 90 deg included angle

# ---------------- revolved body ----------------
mid = (R_DOME * math.cos(math.radians(45.0)),
       Z_DOME + R_DOME * math.sin(math.radians(45.0)))

body = (
    cq.Workplane("XZ")
      .moveTo(0.0, 0.0)
      .lineTo(R_FLANGE, 0.0)          # back face against the wall
      .lineTo(R_FLANGE, T_FLANGE)     # flange rim
      .lineTo(R_STEM, T_FLANGE)       # flange front face
      .lineTo(R_STEM, Z_DOME)         # stem wall
      .lineTo(R_DOME, Z_DOME)         # dome underside (hidden, faces the wall)
      .threePointArc(mid, (0.0, Z_APEX))   # hemispherical dome
      .lineTo(0.0, 0.0)               # close on the axis
      .close()
      .revolve(360.0, (0.0, 0.0), (0.0, 1.0))
)


class CircularEdgeAt(cq.selectors.Selector):
    """Pick the full circular edge of a given radius whose centre lies at height z."""

    def __init__(self, radius, z, tol=1e-3):
        super().__init__()
        self.radius = radius
        self.z = z
        self.tol = tol

    def filter(self, objectList):
        found = []
        for e in objectList:
            try:
                if e.geomType() != "CIRCLE":
                    continue
                if abs(e.radius() - self.radius) > self.tol:
                    continue
                if abs(e.Center().z - self.z) > self.tol:
                    continue
                found.append(e)
            except Exception:
                continue
        return found


# soften the junctions so the bumper does not crack at the neck
body = body.edges(CircularEdgeAt(R_STEM, T_FLANGE)).fillet(1.0)    # stem root
body = body.edges(CircularEdgeAt(R_STEM, Z_DOME)).fillet(1.5)      # stem to dome
body = body.edges(CircularEdgeAt(R_DOME, Z_DOME)).fillet(1.5)      # dome rim
body = body.edges(CircularEdgeAt(R_FLANGE, T_FLANGE)).fillet(1.0)  # flange rim

# ---------------- countersunk M4 screw holes ----------------
cutters = []
for sx in (-1.0, 1.0):
    x = sx * BC_R
    cutters.append(
        cq.Solid.makeCylinder(HOLE_R, T_FLANGE + 4.0,
                              cq.Vector(x, 0.0, -2.0), cq.Vector(0.0, 0.0, 1.0))
    )
    cutters.append(
        cq.Solid.makeCone(0.0, CSK_R, CSK_H,
                          cq.Vector(x, 0.0, T_FLANGE - CSK_H), cq.Vector(0.0, 0.0, 1.0))
    )

body = body.cut(cq.Workplane("XY").add(cq.Compound.makeCompound(cutters)))

result = body
import math
import cadquery as cq

R_FLANGE = 30.0
T_FLANGE = 4.0
R_STEM   = 10.0
H_STEM   = 3.0
R_DOME   = 25.0
Z_DOME   = T_FLANGE + H_STEM
Z_APEX   = Z_DOME + R_DOME

mid = (R_DOME * math.cos(math.radians(45.0)),
       Z_DOME + R_DOME * math.sin(math.radians(45.0)))

body = (
    cq.Workplane("XZ")
      .moveTo(0.0, 0.0)
      .lineTo(R_FLANGE, 0.0)
      .lineTo(R_FLANGE, T_FLANGE)
      .lineTo(R_STEM, T_FLANGE)
      .lineTo(R_STEM, Z_DOME)
      .lineTo(R_DOME, Z_DOME)
      .threePointArc(mid, (0.0, Z_APEX))
      .lineTo(0.0, 0.0)
      .close()
      .revolve(360.0, (0.0, 0.0), (0.0, 1.0))
)


class CircularEdgeAt(cq.selectors.Selector):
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


print("root", len(body.edges(CircularEdgeAt(R_STEM, T_FLANGE)).vals()))
print("neck", len(body.edges(CircularEdgeAt(R_STEM, Z_DOME)).vals()))
print("rim", len(body.edges(CircularEdgeAt(R_DOME, Z_DOME)).vals()))
print("flange", len(body.edges(CircularEdgeAt(R_FLANGE, T_FLANGE)).vals()))

body = body.edges(CircularEdgeAt(R_STEM, T_FLANGE)).fillet(1.0)
body = body.edges(CircularEdgeAt(R_STEM, Z_DOME)).fillet(1.5)
body = body.edges(CircularEdgeAt(R_DOME, Z_DOME)).fillet(1.5)
body = body.edges(CircularEdgeAt(R_FLANGE, T_FLANGE)).fillet(1.0)

print("edges now", len(body.edges().vals()))
result = body
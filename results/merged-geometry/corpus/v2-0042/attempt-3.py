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

result = body
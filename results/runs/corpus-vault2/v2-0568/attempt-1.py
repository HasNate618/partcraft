import cadquery as cq
from math import tan, radians, cos

# ---------------- parameters (mm) ----------------
W       = 220.0   # overall width  (X)
D       = 160.0   # overall depth  (Y)
H_FRONT = 60.0    # front height   (Z)
H_BACK  = 140.0   # back  height   (Z)
WALL    = 5.0     # uniform wall thickness
LIP     = 20.0    # retaining lip above the screen surface
ANG     = 30.0    # screen tilt from horizontal

k = tan(radians(ANG))                     # 0.57735
y_knee   = (H_BACK - H_FRONT) / k         # 138.56 : where the 30 deg slope reaches 140
z_floor0 = H_FRONT - LIP                  # 40.0   : screen plane height at y = 0
z_ceil0  = z_floor0 - WALL / cos(radians(ANG))   # 34.23 : cavity ceiling at y = 0

# ---------------- outer wedge ----------------
outer = (cq.Workplane("YZ")
         .polyline([(0.0, 0.0), (D, 0.0), (D, H_BACK), (y_knee, H_BACK), (0.0, H_FRONT)])
         .close()
         .extrude(W)
         .edges("|Z").fillet(10.0))

# ---------------- tablet pocket : everything above the tilted screen face ----------------
pocket = (cq.Workplane("YZ", origin=(WALL, 0, 0))
          .polyline([(WALL,     z_floor0 + k * WALL),
                     (D - WALL, z_floor0 + k * (D - WALL)),
                     (D - WALL, 300.0),
                     (WALL,     300.0)])
          .close()
          .extrude(W - 2 * WALL))

# ---------------- bottom cavity : keeps walls / floor plate 5 mm ----------------
cavity = (cq.Workplane("YZ", origin=(WALL, 0, 0))
          .polyline([(WALL,     WALL),
                     (D - WALL, WALL),
                     (D - WALL, z_ceil0 + k * (D - WALL)),
                     (WALL,     z_ceil0 + k * WALL)])
          .close()
          .extrude(W - 2 * WALL))

result = outer.cut(pocket).cut(cavity)
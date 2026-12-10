import cadquery as cq
from math import sqrt

# ---------------- dimensions (mm) ----------------
OD_R      = 20.0     # outer radius -> 40 mm dia sheave
THK       = 12.0     # rim width (axial)
BORE_R    = 2.6      # 5.2 mm bore, runs on an M5 bolt / 5 mm shaft
HUB_CH    = 0.5      # bore chamfer
RIM_CH    = 0.8      # outer rim chamfer (print + no wire snag)
GRV_DEPTH = 3.0      # groove depth measured from the OD
ROOT_R    = 1.25     # groove root radius -> seats 2.0-2.5 mm wire

ROOT_BOTTOM = OD_R - GRV_DEPTH        # 17.00  lowest point of groove
ROOT_C      = ROOT_BOTTOM + ROOT_R    # 18.25  centre of root arc
# 90 deg included V (each flank at 45 deg), tangent to the root arc: z = r - c
C      = ROOT_C - ROOT_R * sqrt(2.0)
TAN_R  = ROOT_C - ROOT_R / sqrt(2.0)  # 17.366 tangent point radius
TAN_Z  = ROOT_R / sqrt(2.0)           # 0.884  tangent point height
HALF_W = OD_R - C                     # 3.518  groove half width at the OD

# ---------------- cross section, revolved about the Z axis ----------------
HUB_R  = 6.0     # hub collar radius (12 mm dia boss)
HUB_H  = 1.5     # collar height beyond each rim face
ZH     = THK / 2 + HUB_H   # 7.5  half thickness over the hub

wheel = (
    cq.Workplane("XZ")
    .moveTo(BORE_R, -(ZH - HUB_CH))          # bore, bottom side
    .lineTo(BORE_R + HUB_CH, -ZH)            # bore chamfer
    .lineTo(HUB_R - HUB_CH, -ZH)             # collar face
    .lineTo(HUB_R, -(ZH - HUB_CH))           # collar edge chamfer
    .lineTo(HUB_R, -THK / 2)                 # collar wall
    .lineTo(OD_R - RIM_CH, -THK / 2)         # bottom rim face
    .lineTo(OD_R, -(THK / 2 - RIM_CH))       # rim chamfer
    .lineTo(OD_R, -HALF_W)                   # outer cylindrical land
    .lineTo(TAN_R, -TAN_Z)                   # lower V flank
    .threePointArc((ROOT_BOTTOM, 0.0), (TAN_R, TAN_Z))   # rounded root
    .lineTo(OD_R, HALF_W)                    # upper V flank
    .lineTo(OD_R, THK / 2 - RIM_CH)          # outer land
    .lineTo(OD_R - RIM_CH, THK / 2)          # rim chamfer
    .lineTo(HUB_R, THK / 2)                  # top rim face
    .lineTo(HUB_R, ZH - HUB_CH)              # collar wall
    .lineTo(HUB_R - HUB_CH, ZH)              # collar edge chamfer
    .lineTo(BORE_R + HUB_CH, ZH)             # collar face
    .lineTo(BORE_R, ZH - HUB_CH)             # bore chamfer
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

result = wheel
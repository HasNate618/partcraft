import cadquery as cq
from math import cos, radians

# ---------------- parameters (mm) ----------------
L, D, H = 320.0, 230.0, 40.0      # overall width (X), depth (Y), height (Z)
BASE = 5.0                        # base plate thickness
CHEEK_T = 20.0                    # side cheek thickness (Y)
SLOT_W = 12.0                     # laptop slot width (Y)
WALL_T = 6.0                      # slot side-wall thickness (Y)
R_TOP = 10.0                      # cheek top corner radius
R_WALL = 2.0                      # slot wall top edge round
REC_W, REC_D = 8.0, 3.0           # rubber recess width (Y) / depth (Z)
REC_X0, REC_X1 = 20.0, 300.0      # rubber recess length limits (X)

CY = D / 2.0                      # 115 -> slot centred on the base plate
slot_y0 = CY - SLOT_W / 2.0       # 109 (slot runs 109 .. 121)

def vplate(length, height, r, t):
    """Vertical plate in the XZ plane, thickness t extruded toward -Y from y=0."""
    k = r * cos(radians(45.0))
    return (cq.Workplane("XZ")
            .moveTo(0.0, 0.0)
            .lineTo(length, 0.0)
            .lineTo(length, height - r)
            .threePointArc((length - r + k, height - r + k), (length - r, height))
            .lineTo(r, height)
            .threePointArc((r - k, height - r + k), (0.0, height - r))
            .close()
            .extrude(t))

# base plate: sits on the desk, footprint 320 x 230 x 5
base = cq.Workplane("XY").box(L, D, BASE, centered=(False, False, False))

cheek = vplate(L, H, R_TOP, CHEEK_T)     # y in [-20, 0]
wall = vplate(L, H, R_WALL, WALL_T)      # y in [-6, 0]

part = (base
        .union(cheek.translate((0, CHEEK_T, 0)))                        # y  0..20
        .union(cheek.translate((0, D, 0)))                              # y 210..230
        .union(wall.translate((0, slot_y0, 0)))                         # y 103..109
        .union(wall.translate((0, slot_y0 + SLOT_W + WALL_T, 0))))      # y 121..127

# 3 mm deep rubber recess along the slot floor (leaves 2 mm of base below it)
recess = (cq.Workplane("XY")
          .box(REC_X1 - REC_X0, REC_W, REC_D, centered=(False, False, False))
          .translate((REC_X0, CY - REC_W / 2.0, BASE - REC_D)))

result = part.cut(recess)
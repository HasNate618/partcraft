import cadquery as cq
from math import sqrt, cos, sin, radians

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H, PLATE_T = 44.0, 72.0, 6.0   # wall plate
PLATE_FILLET = 4.0
HOLE_D, CSK_D, CSK_A = 4.3, 8.0, 90.0         # screw holes (No.8 / M4)
SCREW_Y = 27.0

R_IN, R_OUT = 13.0, 16.5     # 26 mm bore, 3.5 mm arm wall
GAP_HALF = 10.5              # 21 mm snap opening
CLIP_H = 30.0                # clip height along the handle axis
CLIP_ZC = 20.0               # clip axis height above the wall face
TIP_CHAMFER = 2.5            # lead-in ramp on the arm tips

# ---------------- wall plate (flat on the bed, z = 0 is the wall face) ----
plate = (
    cq.Workplane("XY")
    .rect(PLATE_W, PLATE_H)
    .extrude(PLATE_T)
    .edges("|Z").fillet(PLATE_FILLET)
    .faces(">Z").workplane()
    .pushPoints([(0.0, SCREW_Y), (0.0, -SCREW_Y)])
    .cskHole(HOLE_D, CSK_D, CSK_A)
)

# ---------------- C-clip: 2D profile in XY, +Y = away from wall ----------
Iy = sqrt(R_IN ** 2 - GAP_HALF ** 2)                 # inner tip y
Cy = sqrt(R_OUT ** 2 - GAP_HALF ** 2) - TIP_CHAMFER # chamfer start on tip face
Dx, Dy = R_OUT * cos(radians(42.0)), R_OUT * sin(radians(42.0))  # chamfer end

clip = (
    cq.Workplane("XY")
    .moveTo(GAP_HALF, Iy)
    .threePointArc((0.0, -R_IN), (GAP_HALF, -Iy))   # bore, wrapping the back
    .lineTo(GAP_HALF, -Cy)                          # tip face
    .lineTo(Dx, -Dy)                                # lead-in chamfer
    .threePointArc((0.0, -R_OUT), (Dx, Dy))         # outer surface
    .lineTo(GAP_HALF, Cy)                           # lead-in chamfer
    .close()                                        # tip face
    .extrude(CLIP_H)
    .rotate((0, 0, 0), (1, 0, 0), 90)               # clip axis -> Y
    .translate((0.0, CLIP_H / 2.0, CLIP_ZC))        # centre on the plate
)

# round off the sharp wedge where the lead-in ramp meets the outer cylinder
def _ramp_tip(edge):
    c = edge.Center()
    return abs(abs(c.x) - Dx) < 0.15 and abs(c.z - (CLIP_ZC + Dy)) < 0.15

clip = clip.edges("|Y").filter(_ramp_tip).fillet(0.8)

result = plate.union(clip)
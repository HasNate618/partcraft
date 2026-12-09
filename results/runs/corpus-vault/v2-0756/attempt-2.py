import math
import cadquery as cq
from cadquery.selectors import NearestToPointSelector

# ---------------- tablet stand, 120 W x 90 D x 100 H (mm) ----------------
# Cross-section drawn in the YZ plane (Y = depth 0..90, Z = height 0..100),
# then extruded symmetrically +/-60 mm in X so the part is 120 mm wide.
# Prints flat on its base, no supports needed.

DEPTH, WIDTH, HEIGHT = 90.0, 120.0, 100.0
BASE_T   = 3.0     # base plate thickness (3 mm walls)
LIP_H    = 8.0     # base lip height above the base top surface
LIP_T    = 3.0     # lip wall thickness
SLOT_W   = 15.0    # slot width, measured perpendicular to the 70 deg tablet plane
BACK_T   = 5.0     # back support plate thickness
ANG      = 70.0    # slot / back support angle from the horizontal base

TAN = 1.0 / cq.math.tan(cq.math.radians(ANG))    # cot(70)
SIN = cq.math.sin(cq.math.radians(ANG))
COS = cq.math.cos(cq.math.radians(ANG))

# reference point: where the tablet's back rests on the base top surface
sy, sz = 35.0, BASE_T

# back support plate: front face through (sy,sz) at 70 deg, 5 mm thick behind it
front_top_y = sy + (HEIGHT - sz) * TAN
by0, bz0 = sy + BACK_T * SIN, sz - BACK_T * COS
back_bot_y = by0 + (sz - bz0) * TAN          # back face where it meets base top
back_top_y = by0 + (HEIGHT - bz0) * TAN      # back face at z = HEIGHT

# front lip: back face 15 mm perpendicular in front of the plate, 3 mm thick
ly0, lz0 = sy - SLOT_W * SIN, sz + SLOT_W * COS
lip_back_bot  = ly0 + (sz - lz0) * TAN
lip_back_top  = ly0 + (BASE_T + LIP_H - lz0) * TAN
fy0, fz0 = ly0 - LIP_T * SIN, lz0 + LIP_T * COS
lip_front_bot = fy0 + (sz - fz0) * TAN
lip_front_top = fy0 + (BASE_T + LIP_H - fz0) * TAN
lip_top_z = BASE_T + LIP_H

pts = [
    (0.0, 0.0),
    (DEPTH, 0.0),
    (DEPTH, BASE_T),
    (back_bot_y, BASE_T),      # base top, running forward to the back support
    (back_top_y, HEIGHT),      # 70 deg back face up to full height
    (front_top_y, HEIGHT),     # top land of the back support (5 mm thick)
    (sy, sz),                  # tablet support face down to the base
    (lip_back_bot, BASE_T),    # slot floor (15 mm wide slot)
    (lip_back_top, lip_top_z), # lip back face, parallel to the tablet
    (lip_front_top, lip_top_z),
    (lip_front_bot, BASE_T),
    (0.0, BASE_T),
]

result = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(WIDTH / 2.0, both=True)
)

# fillet the re-entrant joint where the back support meets the base plate
result = result.edges(
    NearestToPointSelector((0.0, back_bot_y, BASE_T))
).fillet(3.0)

result = result.clean()
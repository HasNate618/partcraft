import cadquery as cq
import math

# ---- parameters (mm) ----
H          = 95.0    # overall stand height
BASE_FRONT = 20.0    # front edge of the base
BASE_BACK  = 96.0    # back edge of the base at floor level
TILT       = 12.0    # phone lean-back angle, deg from vertical
BACK_T     = 13.0    # backrest thickness (horizontal)
SLOT       = 14.0    # phone slot depth (horizontal, at floor level)
FLOOR_Z    = 10.0    # groove floor / top of base
LIP_H      = 18.0    # lip height above groove floor
LIP_T      = 12.0    # lip thickness at its top
WIDTH      = 90.0    # stand width (fits phones up to ~80 mm wide)

t = math.tan(math.radians(TILT))

xi_floor     = (BASE_BACK - BACK_T) + FLOOR_Z * t   # backrest inner face at floor
xb_top       = BASE_BACK + H * t                    # backrest outer face at top
lip_back     = xi_floor - SLOT                      # lip inner face at floor
lip_back_top = lip_back + LIP_H * t                 # lip inner face at lip top

# side profile of the stand (X = depth, Z = height)
pts = [
    (BASE_FRONT, 0.0),                    # front bottom
    (BASE_BACK, 0.0),                     # back bottom
    (xb_top, H),                          # back top (leans back 12 deg)
    (xb_top - BACK_T, H),                 # top face
    (xi_floor, FLOOR_Z),                  # down the phone back plane
    (lip_back, FLOOR_Z),                  # groove floor
    (lip_back_top, FLOOR_Z + LIP_H),      # up the lip, parallel to the phone
    (lip_back_top - LIP_T, FLOOR_Z + LIP_H),  # lip top face
    (lip_back_top - LIP_T, FLOOR_Z),      # lip front face
    (BASE_FRONT, FLOOR_Z),                # front tray surface
]

stand = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(WIDTH)
    .translate((0, WIDTH / 2.0, 0))
)

# soften every edge that runs along Y (the profile corners)
stand = stand.edges("|Y").fillet(2.5)

# charging-cable pass-through in the middle of the groove floor
hole_x = 0.5 * (xi_floor + lip_back)
cable_hole = cq.Solid.makeCylinder(
    4.0, 14.0, cq.Vector(hole_x, 0, -2.0), cq.Vector(0, 0, 1)
)

result = stand.cut(cq.Workplane().newObject([cable_hole]))
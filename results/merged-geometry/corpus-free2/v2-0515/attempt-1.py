import cadquery as cq
import math

# ---- parameters (mm) ----
H         = 95.0     # overall stand height
BASE_FRONT= 20.0     # front edge of the base (desk tray starts here)
BASE_BACK = 96.0     # back edge of base at floor level
TILT      = 12.0     # lean-back angle of the phone (deg from vertical)
BACK_T    = 13.0     # backrest thickness (horizontal)
SLOT      = 14.0     # phone slot depth (horizontal, at floor level)
FLOOR_Z   = 10.0     # height of groove floor / top of base
LIP_H     = 18.0     # lip height above the groove floor
LIP_T     = 12.0     # lip thickness at its top
WIDTH     = 90.0     # stand width (Y)

t = math.tan(math.radians(TILT))

xi_floor = (BASE_BACK - BACK_T) + FLOOR_Z * t   # backrest inner face at floor level
xb_top   = BASE_BACK + H * t                    # backrest outer face at top
lip_back = xi_floor - SLOT                      # lip inner face at floor level
lip_back_top = lip_back + LIP_H * t             # lip inner face at lip top

pts = [
    (BASE_FRONT, 0.0),
    (BASE_BACK, 0.0),
    (xb_top, H),
    (xb_top - BACK_T, H),
    (xi_floor, FLOOR_Z),
    (lip_back, FLOOR_Z),
    (lip_back_top, FLOOR_Z + LIP_H),
    (lip_back_top - LIP_T, FLOOR_Z + LIP_H),
    (lip_back_top - LIP_T, FLOOR_Z),
    (BASE_FRONT, FLOOR_Z),
]

stand = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(WIDTH)
    .translate((0, WIDTH / 2.0, 0))
)

# soft outer/fillet all edges running along Y (the profile corners)
stand = stand.edges("|Y").fillet(2.5)

# charging-cable pass-through in the middle of the groove floor
hole_x = 0.5 * (xi_floor + lip_back)
cable_hole = cq.Solid.makeCylinder(
    4.0, 14.0, cq.Vector(hole_x, 0, -2.0), cq.Vector(0, 0, 1)
)

result = stand.cut(cq.Workplane("XY").newObject([cable_hole]))
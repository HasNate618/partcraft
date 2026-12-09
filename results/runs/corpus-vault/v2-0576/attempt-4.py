import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W            = 240.0   # overall width
PLATE_H      = 180.0   # back plate height
PLATE_T      = 5.0     # back plate thickness
RUN          = 30.0    # shelf horizontal projection
SHELF_T      = 5.0     # shelf thickness
LIP_H        = 15.0    # lip height above the shelf front edge
LIP_T        = 5.0     # lip thickness
ANG          = 15.0    # shelf tilt (tablet recline)
HOLE_D       = 4.5     # screw hole diameter
HOLE_SPACING = 180.0   # screw hole centres
HOLE_Z       = 120.0   # screw hole height above plate bottom

a  = math.radians(ANG)
tn = math.tan(a)
cs = math.cos(a)

y_face      = PLATE_T                 # 5   front face of back plate
y_front     = PLATE_T + RUN           # 35  front edge of shelf
z_top_front = SHELF_T / cs            # 5.176  shelf top surface at its front edge
z_lip_top   = z_top_front + LIP_H     # 20.176 lip top
y_lip_in    = y_front - LIP_T         # 30  lip inner face

def z_top(y):                         # shelf top surface (tilted 15 deg, front low)
    return z_top_front + (y_front - y) * tn

# ---------------- shelf + lip: one extruded profile (YZ plane) ----------------
prof_pts = [
    (2.5,        z_top(2.5) - SHELF_T / cs),  # inside back plate, shelf underside
    (y_front,    0.0),                        # shelf front bottom edge
    (y_front,    z_lip_top),                  # front face: shelf edge + lip outer face
    (y_lip_in,   z_lip_top),                  # lip top face
    (y_lip_in,   z_top(y_lip_in)),            # lip inner face down to shelf surface
    (2.5,        z_top(2.5)),                 # back along tilted shelf surface
]
shelf = cq.Workplane("YZ").polyline(prof_pts).close().extrude(W / 2, both=True)

# ---------------- back plate ----------------
plate = (
    cq.Workplane("XY")
    .box(W, PLATE_T, PLATE_H)
    .translate((0, PLATE_T / 2, PLATE_H / 2))
)

body = plate.union(shelf)

# ---------------- screw holes ----------------
holes = (
    cq.Workplane("XZ")
    .pushPoints([(-HOLE_SPACING / 2, HOLE_Z), (HOLE_SPACING / 2, HOLE_Z)])
    .circle(HOLE_D / 2)
    .extrude(40, both=True)
)
body = body.cut(holes)

# ---------------- finishing fillets ----------------
# rounded outer corners of the back plate
body = (
    body.edges("|Z")
    .filter(lambda e: abs(abs(e.Center().x) - W / 2) < 0.5 and e.Center().y < 10)
    .fillet(8)
)
# blend where the shelf meets the back plate (top and underside)
body = (
    body.edges("|X")
    .filter(lambda e: abs(e.Center().y - PLATE_T) < 0.3 and 6 < e.Center().z < 16)
    .fillet(3)
)
# soften the cradle (lip inner face / shelf surface and lip top edge)
body = (
    body.edges("|X")
    .filter(lambda e: abs(e.Center().y - y_lip_in) < 0.3)
    .fillet(2)
)

result = body
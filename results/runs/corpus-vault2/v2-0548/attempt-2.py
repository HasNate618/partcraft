import cadquery as cq
import math

# ---------------- parameters ----------------
W = 100.0        # width  (X)
D = 80.0         # depth  (Y)
H = 110.0        # height (Z)
WALL = 4.0       # wall thickness
BASE_T = 8.0     # base thickness

PUCK_D = 60.0
PUCK_DEPTH = 8.0

SLOT_W = 13.0    # phone slot width (perpendicular to leaning face)
ANG = 68.0       # lean angle from horizontal
TAN = math.tan(math.radians(90.0 - ANG))   # 0.40403
COS = math.cos(math.radians(90.0 - ANG))
SIN = math.sin(math.radians(90.0 - ANG))

Y0 = -14.0       # Y of leaning face at Z = BASE_T
Z0 = BASE_T

def faceY(z):
    return Y0 + (z - Z0) * TAN

# ---------------- outer wedge profile (YZ plane), extruded in X ----------------
# front face is at -Y, back wall vertical at +D/2
z_top = H
y_top = faceY(z_top)                      # 27.21

# slot groove in the base: back wall = leaning plane, 13mm forward
y_slot_back_top = Y0                       # at Z = BASE_T
y_slot_front_top = Y0 - SLOT_W / SIN       # offset forward, perpendicular
GROOVE_FLOOR = 4.0

pts = [
    (-D/2, 0.0),                 # base front bottom
    ( D/2, 0.0),                 # base back bottom
    ( D/2, H),                   # back top
    ( y_top, H),                 # top front
    ( faceY(GROOVE_FLOOR), GROOVE_FLOOR),        # down leaning face to groove floor
    ( faceY(GROOVE_FLOOR) - SLOT_W/SIN, GROOVE_FLOOR),  # groove floor forward
    (-D/2, GROOVE_FLOOR),        # groove front wall out to base front
    (-D/2, 0.0),
]

outer = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W)          # extrudes in +X from x=0
    .translate((-W/2, 0, 0))
)

body = outer

# ---------------- hollow from the back: 4mm walls, 8mm base ----------------
# cavity front boundary: plane parallel to leaning face, offset back so the
# leaning front wall is thick enough for the 8mm deep puck pocket
front_wall_perp = 20.0
cav = (
    cq.Workplane("YZ")
    .polyline([
        ( faceY(BASE_T) + front_wall_perp / SIN, BASE_T),
        ( D/2 + 5, BASE_T),
        ( D/2 + 5, H - WALL),
        ( faceY(H - WALL) + front_wall_perp / SIN, H - WALL),
    ])
    .close()
    .extrude(W - 2*WALL)
    .translate((-(W - 2*WALL)/2, 0, 0))
)
body = body.cut(cav)

# ---------------- wireless puck pocket ----------------
# centered on the leaning face, mid height, cut perpendicular to the face
puck_cz = 62.0
puck_cy = faceY(puck_cz)
# build a cylinder aligned to the face normal and cut it
pocket = (
    cq.Workplane("XY")
    .circle(PUCK_D/2)
    .extrude(PUCK_DEPTH)
)
# normal of the leaning face (pointing forward/out of the face): (-SIN, COS) in YZ
pocket = pocket.rotate((0,0,0), (1,0,0), ANG)   # tilt so the cylinder axis = face normal
pocket = pocket.translate((0, puck_cy, puck_cz))
# nudge it so it starts outside the face and cuts exactly PUCK_DEPTH in
pocket = pocket.translate((0, -0.5*math.cos(math.radians(90-ANG)), 0.5*math.sin(math.radians(90-ANG))))
pocket = pocket.translate((0, 0, -0.5))
body = body.cut(pocket)

result = body
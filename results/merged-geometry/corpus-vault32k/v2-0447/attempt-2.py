import cadquery as cq
import math

# ---------------- parameters ----------------
BASE_DIA = 90.0
BASE_H = 8.0

TILT_DEG = 30.0          # cradle lean back from vertical
PLATE_T = 16.0           # cradle plate thickness (along the face normal)
CRADLE_W = 50.0          # cradle width (Y)
TOP_Z = 55.0             # overall height of the dock
X_FRONT = 12.0           # bottom edge of watch face, on the base top

POCKET_W = 12.0          # central slot width
POCKET_L = 32.0          # slot length along the incline
POCKET_D = 10.0          # slot depth  -> 6 mm back wall

RECESS_DIA = 25.0        # underside cable channel
RECESS_H = 5.0
CABLE_DIA = 6.0
SLOT_W = 10.0

rad = math.radians(TILT_DEG)
c30, s30 = math.cos(rad), math.sin(rad)

# direction vectors (in the XZ plane, y = 0)
d = cq.Vector(-s30, 0.0, c30)   # up the incline
n = cq.Vector(c30, 0.0, s30)    # outward normal of the watch face

FACE_L = (TOP_Z - BASE_H) / c30          # ~54.27 mm

A = cq.Vector(X_FRONT, 0.0, BASE_H)      # bottom edge of the watch face
B = A + d * FACE_L                       # top edge of the watch face
A2 = A - n * PLATE_T                     # bottom of the back face (z = 0)
B2 = B - n * PLATE_T                     # top of the back face

# ---------------- cradle ----------------
cradle = (
    cq.Workplane("XZ")
    .polyline([(A.x, A.z), (B.x, B.z), (B2.x, B2.z), (A2.x, A2.z)])
    .close()
    .extrude(CRADLE_W / 2.0, both=True)
    .faces(">Z")
    .edges()
    .chamfer(2.0)
    .edges("|Y")
    .chamfer(1.5)
)

# ---------------- base ----------------
base = (
    cq.Workplane("XY")
    .circle(BASE_DIA / 2.0)
    .extrude(BASE_H)
    .faces("<Z")
    .edges()
    .chamfer(1.5)
    .faces(">Z")
    .edges()
    .chamfer(1.5)
)

dock = base.union(cradle)

# ---------------- charger puck slot ----------------
face_c = A + d * (FACE_L / 2.0)          # centre of the watch face
floor_c = face_c - n * POCKET_D          # centre of the pocket floor

pocket = (
    cq.Workplane(cq.Plane(origin=floor_c, xDir=d, normal=n))
    .slot2D(POCKET_W, POCKET_L - POCKET_W)
    .extrude(POCKET_D + 5.0)
)
dock = dock.cut(pocket)

# ---------------- cable hole: pocket floor -> underside channel ----------------
cable = (
    cq.Workplane(cq.Plane(origin=floor_c + d * 2.0, xDir=n, normal=-d))
    .circle(CABLE_DIA / 2.0)
    .extrude(45.0)
)
dock = dock.cut(cable)

# ---------------- underside cable channel + exit slot ----------------
recess = (
    cq.Workplane("XY", origin=(0, 0, -1.0))
    .circle(RECESS_DIA / 2.0)
    .extrude(RECESS_H + 1.0)
)
dock = dock.cut(recess)

slot = (
    cq.Workplane("XY", origin=(0, 0, -1.0))
    .box(BASE_DIA / 2.0 + 20.0, SLOT_W, RECESS_H + 1.0, centered=(False, True, False))
)
dock = dock.cut(slot)

result = dock
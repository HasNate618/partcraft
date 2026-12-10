import cadquery as cq
import math

# ---------- dimensions (mm) ----------
BASE_L, BASE_W, BASE_T = 145.0, 70.0, 10.0   # footprint plate
CORNER_R = 16.0
PLATE_L = 137.0                              # backrest length (X)
PLATE_T = 10.0                               # backrest thickness
TILT_DEG = 12.0                              # lean back from vertical
TOP_Z = 88.0                                 # overall height
FLOOR_Z = BASE_T

t = math.radians(TILT_DEG)

# ---------- base plate ----------
base = (
    cq.Workplane("XY")
    .rect(BASE_L, BASE_W)
    .extrude(BASE_T)
    .edges("|Z")
    .fillet(CORNER_R)
)
base = base.faces(">Z").edges().fillet(3.0)
base = base.faces("<Z").edges().chamfer(1.5)

# ---------- underside pocket: less plastic, still flat-printing ----------
pocket = (
    cq.Workplane("XY")
    .workplane(offset=-0.5)
    .rect(BASE_L - 16.0, BASE_W - 16.0)
    .extrude(5.5)
    .edges("|Z")
    .fillet(12.0)
)
base = base.cut(pocket)

# ---------- tilted backrest ----------
# side profile in the YZ plane: (y, z)
fb = (8.0, 8.0)                                    # front face, bottom (buried)
ft = (fb[0] + (TOP_Z - fb[1]) * math.tan(t), TOP_Z)  # front face, top
ny, nz = PLATE_T * math.cos(t), -PLATE_T * math.sin(t)
bb = (fb[0] + ny, fb[1] + nz)
bt = (ft[0] + ny, ft[1] + nz)

plate = (
    cq.Workplane("YZ")
    .polyline([fb, bb, bt, ft])
    .close()
    .extrude(PLATE_L)
    .translate((-PLATE_L / 2.0, 0, 0))
)
plate = plate.edges().fillet(3.5)

# ---------- front retaining lip ----------
lip = (
    cq.Workplane("XY")
    .workplane(offset=8.0)
    .center(0, -30.5)
    .rect(110.0, 9.0)
    .extrude(12.0)
)
lip = lip.edges().fillet(3.0)

# ---------- assemble ----------
stand = base.union(plate).union(lip).clean()

# soften the concave joint where the backrest grows out of the base
def at_joint(e):
    c = e.Center()
    return abs(c.z - FLOOR_Z) < 0.7 and 2.0 < c.y < 20.0

try:
    stand = stand.edges().filter(at_joint).fillet(2.0)
except Exception:
    pass

result = stand
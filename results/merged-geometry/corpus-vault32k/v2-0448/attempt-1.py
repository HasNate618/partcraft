import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D          = 320.0, 240.0      # width (X), depth (Y)
H_FRONT       = 12.0              # height of front edge
H_BACK        = 110.0             # height of back edge
WALL          = 5.0               # shell wall thickness
LIP_H, LIP_T  = 60.0, 8.0         # front lip height / thickness
FIL           = 4.0               # fillet radius on exposed edges
SLOT_W        = 8.0               # slot width  (X)
SLOT_L        = 30.0              # slot length (Y)
N_SLOTS       = 5
SLOT_YC       = 140.0             # slot centre along the slope

SLOPE = (H_BACK - H_FRONT) / D
def top_z(y):
    return H_FRONT + SLOPE * y

# ---------------- outer solid: wedge + front lip ----------------
wedge = (
    cq.Workplane("YZ")
    .polyline([(0, 0), (D, 0), (D, H_BACK), (0, H_FRONT)])
    .close()
    .extrude(W)
)
lip = cq.Workplane("XY").box(W, LIP_T, LIP_H, centered=(False, False, False))
body = wedge.union(lip)

# ---------------- 4 mm fillets on every exposed edge (not the bed face) -------
class Exposed(cq.Selector):
    def filter(self, objectList):
        return [e for e in objectList if e.Center().z > 1.0]

body = body.edges(Exposed()).fillet(FIL)

# ---------------- hollow the underside (5 mm walls, open bottom) -------------
cav = (
    cq.Workplane("YZ")
    .polyline([
        (LIP_T, -2.0),
        (D - WALL, -2.0),
        (D - WALL, top_z(D - WALL) - WALL),
        (LIP_T, top_z(LIP_T) - WALL),
    ])
    .close()
    .extrude(W - 2 * WALL)
    .translate((WALL, 0, 0))
)
body = body.cut(cav)

# ---------------- five 30 x 8 ventilation slots ----------------
pitch = W / N_SLOTS
centres = [(pitch * (i + 0.5), SLOT_YC) for i in range(N_SLOTS)]
slots = cq.Workplane("XY").pushPoints(centres).box(SLOT_W, SLOT_L, 200)
body = body.cut(slots)

result = body
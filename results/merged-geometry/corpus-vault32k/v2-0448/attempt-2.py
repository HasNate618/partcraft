import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D          = 320.0, 240.0      # width (X), depth (Y)
H_FRONT       = 12.0              # height of the front edge
H_BACK        = 110.0             # height of the back edge
WALL          = 5.0               # shell wall thickness
LIP_H, LIP_T  = 60.0, 8.0         # front lip height / thickness
FIL           = 4.0               # fillet radius on exposed edges
SLOT_W        = 8.0               # slot width  (X)
SLOT_L        = 30.0              # slot length (Y)
N_SLOTS       = 5
SLOT_YC       = 140.0             # slot centre measured up the slope

SLOPE = (H_BACK - H_FRONT) / D
def top_z(y):
    return H_FRONT + SLOPE * y

class VertAt(cq.Selector):
    """select the vertices nearest to a list of points"""
    def __init__(self, pts, tol=0.6):
        self.pts = [cq.Vector(*p) for p in pts]
        self.tol = tol
    def filter(self, objectList):
        return [v for v in objectList
                if any((v.Center() - p).Length < self.tol for p in self.pts)]

# ---------------- side profile (YZ plane: local u = Y, local v = Z) ----------
# bottom -> back -> slope -> lip inner face -> rounded lip top -> front face
profile = (
    cq.Workplane("YZ")
    .moveTo(0, 0)
    .lineTo(D, 0)
    .lineTo(D, H_BACK)
    .lineTo(LIP_T, top_z(LIP_T))          # sloped top surface
    .lineTo(LIP_T, LIP_H - FIL)           # lip inner face
    .threePointArc((LIP_T - FIL, LIP_H), (0, LIP_H - FIL))   # 4 mm round lip top
    .lineTo(0, 0)                         # front face
    .close()
)

# 4 mm rounds on the two remaining profile corners (back top, lip/slope junction)
profile = profile.vertices(
    VertAt([(0, D, H_BACK), (0, LIP_T, top_z(LIP_T))])
).fillet(FIL)

body = profile.extrude(W)

# 4 mm fillets on the six vertical corner edges
body = body.edges("|Z").fillet(FIL)

# ---------------- hollow underside: 5 mm walls, open bottom ----------------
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
body = body.cut(cq.Workplane("XY").pushPoints(centres).box(SLOT_W, SLOT_L, 200))

result = body
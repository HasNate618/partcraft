import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_LEN   = 150.0   # depth along X, runs under the books
BASE_WID   = 140.0   # width along Y (book depth on the shelf)
BASE_THK   = 6.0
CORNER_R   = 18.0    # rounded plan corners
BASE_BACK  = -45.0   # rear edge of base
PLATE_THK  = 6.0
PLATE_HGT  = 130.0
PLATE_WID  = BASE_WID
RIB_THK    = 10.0
RIB_BACK_X = -43.0
RIB_HGT    = 90.0
RIB_Y      = 51.0    # centreline of the two gussets

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .box(BASE_LEN, BASE_WID, BASE_THK, centered=(True, True, False))
    .translate((BASE_BACK + BASE_LEN / 2.0, 0, 0))
    .edges("|Z")
    .fillet(CORNER_R)
)

# ---------------- upright plate ----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_THK, PLATE_WID, PLATE_HGT, centered=(True, True, False))
    .translate((PLATE_THK / 2.0, 0, 0))
    .faces(">Z")
    .edges()
    .fillet(2.0)
)

# ---------------- two triangular gussets behind the plate ----------------
rib = (
    cq.Workplane("XZ")
    .polyline([(0.0, BASE_THK), (RIB_BACK_X, BASE_THK), (0.0, RIB_HGT)])
    .close()
    .extrude(RIB_THK / 2.0, both=True)
    .translate((0, RIB_Y, 0))
)
ribs = rib.union(rib.mirror("XZ"))

# ---------------- combine ----------------
result = base.union(plate).union(ribs).clean()
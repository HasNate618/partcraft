import cadquery as cq

# ---------------- dimensions (mm) ----------------
BASE_L = 50.0      # X
BASE_W = 30.0      # Y
BASE_T = 6.0       # Z
CORNER_R = 5.0
TOP_CHAMFER = 1.0

LUG_W = 20.0       # lug width along X
LUG_T = 6.0        # lug thickness along Y
LUG_GAP = 8.0      # clear slot between lugs for the lever
LUG_TOP_R = LUG_W / 2.0

PIVOT_Z = 28.0     # pivot axis height above base underside
PIVOT_D = 6.0      # pivot pin bore

MOUNT_D = 5.0      # M4 clearance
MOUNT_X = 18.0

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .box(BASE_L, BASE_W, BASE_T, centered=(True, True, False))
    .edges("|Z")
    .fillet(CORNER_R)
    .faces(">Z")
    .edges()
    .chamfer(TOP_CHAMFER)
)

# mounting holes cut into the plate before the lugs go on
base = (
    base.faces(">Z")
    .workplane()
    .pushPoints([(-MOUNT_X, 0.0), (MOUNT_X, 0.0)])
    .hole(MOUNT_D)
)

# ---------------- upright lugs ----------------
def make_lug(y_min):
    """Clevis lug: flat sides, semicircular top around the pivot axis."""
    prof = (
        cq.Workplane("XZ")                     # local u -> X, v -> Z, normal -Y
        .moveTo(-LUG_W / 2.0, BASE_T)
        .lineTo(-LUG_W / 2.0, PIVOT_Z)
        .threePointArc((0.0, PIVOT_Z + LUG_TOP_R), (LUG_W / 2.0, PIVOT_Z))
        .lineTo(LUG_W / 2.0, BASE_T)
        .close()
    )
    return prof.extrude(LUG_T).translate((0.0, y_min + LUG_T, 0.0))

y_in = LUG_GAP / 2.0
part = base.union(make_lug(y_in)).union(make_lug(-y_in - LUG_T))

# ---------------- pivot bore through both lugs ----------------
bore = (
    cq.Workplane("XZ")
    .center(0.0, PIVOT_Z)
    .circle(PIVOT_D / 2.0)
    .extrude(BASE_W, both=True)
)
part = part.cut(bore)

# ---------------- cast-style fillet at the lug / base junctions ----------------
solid = part.val()
junction = [
    e
    for e in solid.Edges()
    if abs(e.Center().z - BASE_T) < 1e-6
    and abs(e.Center().x) <= 11.0
    and abs(e.Center().y) <= 11.0
]
part = cq.Workplane("XY").newObject([solid.fillet(2.0, junction)])

result = part
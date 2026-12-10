import cadquery as cq

# ---------------- overall envelope (mm) ----------------
W, D, H = 90.0, 60.0, 50.0

# ---------------- design constants ----------------
WALL       = 5.0    # nominal wall thickness between the two bores
BASE       = 8.0    # solid base slab thickness
HOLE_D     = 28.0   # brush handle bore diameter
HOLE_DEPTH = 35.0   # bore depth from the top face
CORNER_R   = 12.0   # vertical corner radius
TOP_R      = 3.0    # top rim radius
BOT_R      = 2.0    # bottom rim radius
SLOT_W     = 10.0   # drainage slot width
NOTCH_W    = 20.0   # rear cable notch width
NOTCH_H    = 15.0   # rear cable notch height
NOTCH_D    = 10.0   # rear cable notch depth (from rear face)

HOLE_R  = HOLE_D / 2.0                 # 14.0
HOLE_X  = (HOLE_D + WALL) / 2.0        # 16.5 -> 5 mm rib between the bores
FLOOR_Z = H - HOLE_DEPTH               # 15.0 -> bore floor height

# ---------------- shell: box, rounded corners + rims ----------------
dock = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(True, True, False))
    .edges("|Z").fillet(CORNER_R)
    .edges(">Z").fillet(TOP_R)
    .edges("<Z").fillet(BOT_R)
)

# ---------------- two 28 mm bores, 35 mm deep ----------------
for sx in (-1.0, 1.0):
    bore = (
        cq.Workplane("XY", origin=(sx * HOLE_X, 0.0, FLOOR_Z))
        .circle(HOLE_R)
        .extrude(H - FLOOR_Z + 5.0)
    )
    dock = dock.cut(bore)

# ---------------- drainage slot tool ----------------
# bore cylinder clipped to a 10 mm wide slab: slot follows the bore wall
col = (
    cq.Workplane("XY", origin=(0.0, 0.0, -1.0))
    .circle(HOLE_R)
    .extrude(FLOOR_Z + 1.0)
)
slab = (
    cq.Workplane("XY", origin=(0.0, 0.0, -1.0))
    .box(SLOT_W, D, FLOOR_Z + 1.0, centered=(True, True, False))
)
slot = col.intersect(slab)

for sx in (-1.0, 1.0):
    dock = dock.cut(slot.translate((sx * HOLE_X, 0.0, 0.0)))

# ---------------- rear cable notch (open at rear + underside) ----------------
notch = (
    cq.Workplane("XY", origin=(0.0, D / 2 - NOTCH_D / 2, -1.0))
    .box(NOTCH_W, NOTCH_D, NOTCH_H + 1.0, centered=(True, True, False))
)
dock = dock.cut(notch)

result = dock.clean()
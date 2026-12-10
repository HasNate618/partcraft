import cadquery as cq

# ---------------- dimensions (mm) ----------------
SHELF_T   = 18.0   # nominal shelf thickness the clip is designed around
CLEAR     = 0.7    # slot clearance (before the grip ribs bite)
LIP_H     = 30.0   # lip height above the shelf top
PLATE_T   = 5.0    # front plate thickness
TOP_ARM_T = 2.0    # arm thickness on top of the shelf
TOP_ARM_L = 40.0   # how far it reaches back over the shelf
RAMP_L    = 8.0    # lead-in ramp so the roll can climb the 2 mm plate
BOT_ARM_L = 27.0   # lower arm length under the shelf
BOT_ARM_T = 3.0
WIDTH     = 80.0   # along the shelf edge
RIB_H     = 0.5    # grip ribs on the shelf-facing face
RIB_W     = 1.2

slot  = SHELF_T + CLEAR             # 18.7
z_bot = -(slot + BOT_ARM_T)         # -21.7

# ---------------- 2D profile in the XZ plane ----------------
# x = depth into the shelf, z = height (shelf top at z = 0)
pts = [
    (-PLATE_T, LIP_H),                       # lip, outer top
    (0.0,      LIP_H),                       # lip, inner top
    (0.0,      TOP_ARM_T),                   # lip face down to the arm top
    (TOP_ARM_L - RAMP_L, TOP_ARM_T),         # top arm, flat
    (TOP_ARM_L, 0.0),                        # ramp down to shelf level
    (0.0,      0.0),                         # arm underside (sits on shelf)
    (0.0,      -slot),                       # front plate, inside slot
    (BOT_ARM_L, -slot),                      # lower arm, shelf-facing face
    (BOT_ARM_L + BOT_ARM_T, z_bot),          # lead-in chamfer on the tip
    (-PLATE_T, z_bot),                       # underside / bottom skirt
]

b = cq.Workplane("XZ").polyline(pts).close().extrude(WIDTH)
bb = b.val().BoundingBox()
b = b.translate((0.0, -(bb.ymin + bb.ymax) / 2.0, 0.0))

# ---------------- grip ribs on the underside arm ----------------
y = -WIDTH / 2.0 + 6.0
while y <= WIDTH / 2.0 - 6.0 + 1e-6:
    rib = (
        cq.Workplane("XY")
        .box(18.0, RIB_W, RIB_H)
        .translate((12.0, y, -slot + RIB_H / 2.0))
    )
    b = b.union(rib)
    y += 10.0

# ---------------- soften the lip crown ----------------
b = b.faces(">Z").edges("|Y").fillet(2.3)

# ---------------- orient for printing (front plate down on the bed) ------
b = b.rotate((0, 0, 0), (0, 1, 0), -90)
bb = b.val().BoundingBox()
b = b.translate((-(bb.xmin + bb.xmax) / 2.0,
                 -(bb.ymin + bb.ymax) / 2.0,
                 -bb.zmin))

result = b
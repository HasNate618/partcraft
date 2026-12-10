import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_X, BASE_Y, BASE_H = 140.0, 110.0, 8.0
BASE_R = 16.0
MAST_Y = 20.0                    # mast centre line (behind base centre)
MAST_W0, MAST_D0 = 58.0, 18.0    # mast section at z = 3
MAST_W1, MAST_D1 = 36.0, 14.0    # mast section at z = 185
MAST_TOP = 185.0
TILT = 15.0                      # phone leans back this many degrees

CRADLE_W, CRADLE_D, CRADLE_H = 98.0, 32.0, 58.0
SLOT_W, SLOT_D = 84.0, 14.0      # phone pocket
SLOT_FLOOR = 18.0                # pocket floor above cradle underside
LIP_H = 14.0                     # front retaining lip height
CRADLE_Z = 180.0                 # cradle underside after flattening

# ---------------- base ----------------
base = cq.Workplane("XY").box(BASE_X, BASE_Y, BASE_H, centered=(True, True, False))
base = base.edges("|Z").fillet(BASE_R)
base = base.faces(">Z").fillet(3.0)
base = base.faces("<Z").chamfer(1.0)

# ---------------- tapered mast ----------------
mast = (
    cq.Workplane("XY")
    .center(0, MAST_Y)
    .workplane(offset=3)
    .rect(MAST_W0, MAST_D0)
    .workplane(offset=MAST_TOP - 3)
    .rect(MAST_W1, MAST_D1)
    .loft()
)

# ---------------- tilted phone cradle ----------------
cradle = cq.Workplane("XY").box(CRADLE_W, CRADLE_D, CRADLE_H, centered=(True, True, False))

# phone pocket, open at the top
cradle = cradle.cut(
    cq.Workplane("XY")
    .box(SLOT_W, SLOT_D, CRADLE_H, centered=(True, True, False))
    .translate((0, 1, SLOT_FLOOR))
)
# trim the front wall back to a short retaining lip
cradle = cradle.cut(
    cq.Workplane("XY")
    .box(CRADLE_W + 40, 20, CRADLE_H, centered=(True, True, False))
    .translate((0, -CRADLE_D / 2, SLOT_FLOOR + LIP_H))
)
# charging-cable notch through the middle of the lip
cradle = cradle.cut(
    cq.Workplane("XY")
    .box(14, 21, 20, centered=(True, True, False))
    .translate((0, -15.5, SLOT_FLOOR - 1))
)
# lean the cradle back, place it on the mast, flatten its underside
cradle = cradle.rotate((0, 0, 0), (1, 0, 0), -TILT)
cradle = cradle.translate((0, 0, CRADLE_Z))
cradle = cradle.cut(
    cq.Workplane("XY").box(400, 400, 400, centered=(True, True, False)).translate((0, 0, CRADLE_Z - 400))
)

result = base.union(mast).union(cradle)
import cadquery as cq
from cadquery import Vector

# ---------------- dimensions ----------------
PLATE_W, PLATE_H, PLATE_T = 35.0, 80.0, 6.0
HOLE_D, HOLE_GAP = 4.0, 55.0
ROD_R = 3.0
BEND_R = 20.0
ARM_Z = 30.0
ARM_FWD = 35.0
TAIL_LEN = 20.0
BALL_R = 5.0

plate_face_y = PLATE_T                        # 6
bend_y = plate_face_y + ARM_FWD               # 41
bend_c = Vector(0, bend_y, ARM_Z + BEND_R)    # (0, 41, 50)
hook_top_z = ARM_Z + 2.0 * BEND_R             # 70
ball_y = bend_y - TAIL_LEN                    # 21

# ---------------- back plate ----------------
plate = cq.Workplane("XY").box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, False))
plate = plate.edges("|Y").fillet(6.0)

# two 4 mm through holes, 55 mm apart, centred on the plate
for z in (PLATE_H / 2.0 - HOLE_GAP / 2.0, PLATE_H / 2.0 + HOLE_GAP / 2.0):
    hole = cq.Solid.makeCylinder(HOLE_D / 2.0, 40.0, Vector(0, -10, z), Vector(0, 1, 0))
    plate = plate.cut(cq.Workplane(obj=hole))

# ---------------- rod: arm, hook bend, tail, ball ----------------
# straight arm from inside the plate forward 35 mm past the plate face
arm = cq.Solid.makeCylinder(ROD_R, 41.0, Vector(0, 1.0, ARM_Z), Vector(0, 1, 0))

# 180 deg bend of 20 mm centreline radius, in the vertical plane, opening toward the plate
torus = cq.Solid.makeTorus(BEND_R, ROD_R, bend_c, Vector(1, 0, 0))
half = torus.cut(cq.Solid.makeBox(200, 141, 200, Vector(-100, -100, -50)))  # keep Y >= 41

# straight tail back toward the plate, overlapping the top of the bend
tail = cq.Solid.makeCylinder(ROD_R, 22.0, Vector(0, 20.0, hook_top_z), Vector(0, 1, 0))

# 10 mm ball tip
ball = cq.Solid.makeSphere(BALL_R, Vector(0, ball_y, hook_top_z))

combined = plate.val().fuse(arm, half, tail, ball)
combined = combined.clean()
solids = combined.Solids()
result = solids[0]
import cadquery as cq

# ---------------- dimensions ----------------
BP_W, BP_T, BP_H = 50.0, 6.0, 80.0     # backplate
ARM_W, ARM_T = 20.0, 6.0               # arm width / thickness
ROOT_Y = BP_T                          # arm starts on plate front face
R0 = 32.0                              # arm root centreline height
RISE = 20.0                            # upturned tip rise
REACH = 60.0                           # forward reach from plate face
RC = R0 + RISE                         # arc centre height
CEN_Y = ROOT_Y + REACH - RISE - ARM_T / 2.0  # arc start y (straight run end)

# straight run: root y -> CEN_Y at height R0 (centreline)
STRAIGHT_END = ROOT_Y + REACH - RISE   # 46 -> arc starts here
# quarter arc radius 20 (centreline) at end of straight run, centre (46, 52)
CY = STRAIGHT_END                      # arc centre y
CZ = RC                                # arc centre z
R_MID = RISE                           # 20 mm centreline radius
R_IN = R_MID - ARM_T / 2.0             # 17
R_OUT = R_MID + ARM_T / 2.0            # 23

TOP = R0 + ARM_T / 2.0                 # 35
BOT = R0 - ARM_T / 2.0                 # 29
k = 0.70710678
inner_mid = (CY + R_IN * k, CZ - R_IN * k)
outer_mid = (CY + R_OUT * k, CZ - R_OUT * k)
inner_end = (CY + R_IN, CZ)            # (63, 52)
outer_end = (CY + R_OUT, CZ)           # (69, 52)
outer_start = (CY, CZ - R_OUT)         # (46, 29)

# ---------------- backplate ----------------
plate = (
    cq.Workplane("XY")
    .box(BP_W, BP_T, BP_H, centered=(True, False, False))
    .edges("|Y").fillet(6.0)
)

# ---------------- countersunk mounting holes ----------------
# 5 mm through hole, 10 mm countersink, 90 deg, head flush on front face (y = 6)
for z in (BP_H / 2.0 - 20.0, BP_H / 2.0 + 20.0):
    thru = cq.Solid.makeCylinder(2.5, BP_T, cq.Vector(0, 0, z), cq.Vector(0, 1, 0))
    csk = cq.Solid.makeCone(2.5, 5.0, 2.5, cq.Vector(0, BP_T - 2.5, z), cq.Vector(0, 1, 0))
    plate = plate.cut(thru).cut(csk)

# ---------------- hook arm (profile in Y-Z plane, width in X) ----------------
arm = (
    cq.Workplane("YZ")
    .moveTo(ROOT_Y, TOP)
    .lineTo(STRAIGHT_END, TOP)
    .threePointArc(inner_mid, inner_end)
    .lineTo(outer_end[0], outer_end[1])
    .threePointArc(outer_mid, outer_start)
    .lineTo(ROOT_Y, BOT)
    .close()
    .extrude(ARM_W)
    .translate((-ARM_W / 2.0, 0, 0))
)

result = plate.union(arm)

print(result.val().isValid(), result.val().isClosed())
print(result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)
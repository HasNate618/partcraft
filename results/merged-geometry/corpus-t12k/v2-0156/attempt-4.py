import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_H   = 60.0   # back plate height
PLATE_W   = 25.0   # back plate width  (= 25 mm dia mounting boss section)
PLATE_T   = 5.0    # thickness through
SCREW_D   = 4.0
SCREW_SP  = 40.0   # vertical screw spacing
ARM_W     = 16.0   # hook arm width
ARM_T     = 5.0    # hook arm thickness
ARM_REACH = 30.0   # forward projection from plate front face
LIP_H     = 12.0   # upturned lip height
LIP_T     = 5.0    # lip thickness

Y1          = PLATE_T           # plate front face (Y)
ARM_START   = 2.0               # arm root buried inside plate
TIP_Y       = Y1 + ARM_REACH    # arm tip plane
LIP_ROOT_Y  = TIP_Y - LIP_T     # lip root plane
ZB, ZT      = -ARM_T / 2, ARM_T / 2           # arm bottom / top
ZLIP        = ZT + LIP_H                      # lip top
K           = 0.7071067811865476              # cos 45

# ---------------- back plate / mounting boss (wall face at Y=0) ----------------
plate = (
    cq.Workplane("XZ")
    .slot2D(PLATE_H, PLATE_W, 90)     # stadium: 60 tall, 25 wide (R12.5 ends)
    .extrude(-PLATE_T)                # towards +Y -> Y in [0, 5]
)
plate = (
    plate
    .edges(cq.selectors.BoxSelector((-14.0, -0.6, -32.0), (14.0, 0.6, 32.0)))
    .fillet(1.5)                      # back face rim
    .edges(cq.selectors.BoxSelector((-14.0, Y1 - 0.6, -32.0), (14.0, Y1 + 0.6, 32.0)))
    .fillet(1.5)                      # front face rim
)

# ---------------- hook arm + upturned lip ----------------
# side profile in YZ (u = forward Y, v = up Z), all corners pre-rounded
r1, r2 = 2.0, 4.0                     # tip radii, coat-seat radius
arm = (
    cq.Workplane("YZ")
    .moveTo(ARM_START, ZB)
    .lineTo(TIP_Y - r1, ZB)                                        # underside
    .threePointArc((TIP_Y - r1 + r1 * K, ZB + r1 - r1 * K),
                   (TIP_Y, ZB + r1))                               # tip underside R2
    .lineTo(TIP_Y, ZLIP - r1)                                      # lip front face
    .threePointArc((TIP_Y - r1 + r1 * K, ZLIP - r1 + r1 * K),
                   (TIP_Y - r1, ZLIP))                             # lip tip R2
    .lineTo(LIP_ROOT_Y + r1, ZLIP)                                 # lip top
    .threePointArc((LIP_ROOT_Y + r1 - r1 * K, ZLIP - r1 + r1 * K),
                   (LIP_ROOT_Y, ZLIP - r1))                        # lip top R2
    .lineTo(LIP_ROOT_Y, ZT + r2)                                   # lip back face
    .threePointArc((LIP_ROOT_Y - r2 + r2 * K, ZT + r2 - r2 * K),
                   (LIP_ROOT_Y - r2, ZT))                          # coat seat R4
    .lineTo(ARM_START, ZT)                                         # arm top
    .close()
    .extrude(ARM_W / 2, both=True)                                 # X in [-8, 8]
)

# soften the two side rims of the arm
arm = (
    arm
    .edges(cq.selectors.BoxSelector((-9.0, 1.0, -4.0), (-7.0, TIP_Y + 1.0, 16.0)))
    .fillet(1.2)
    .edges(cq.selectors.BoxSelector((7.0, 1.0, -4.0), (9.0, TIP_Y + 1.0, 16.0)))
    .fillet(1.2)
)

# ---------------- union + root gusset ----------------
hook = plate.union(arm)
hook = (
    hook
    .edges(cq.selectors.BoxSelector((-9.5, Y1 - 0.6, -4.0), (9.5, Y1 + 0.6, 4.0)))
    .fillet(2.0)
)

# ---------------- screw holes ----------------
for z in (-SCREW_SP / 2.0, SCREW_SP / 2.0):
    cutter = (
        cq.Workplane("XZ")
        .moveTo(0.0, z)
        .circle(SCREW_D / 2.0)
        .extrude(14.0, both=True)
    )
    hook = hook.cut(cutter)

# break the screw-hole rims
hook = (
    hook
    .edges(cq.selectors.BoxSelector((-2.6, -0.6, -22.6), (2.6, 0.6, 22.6)))
    .fillet(0.5)
    .edges(cq.selectors.BoxSelector((-2.6, Y1 - 0.6, -22.6), (2.6, Y1 + 0.6, 22.6)))
    .fillet(0.5)
)

result = hook
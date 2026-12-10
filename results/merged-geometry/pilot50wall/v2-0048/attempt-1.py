import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H, PLATE_T = 80.0, 120.0, 5.0     # backplate
ARM_W, ARM_T              = 40.0, 8.0            # cradle width / arm thickness
DEPTH                     = 90.0                 # overall projection from wall
HOLE_D, HOLE_SPACING      = 6.0, 80.0            # mounting holes

R_IN  = 16.0                                     # cradle inner radius
R_OUT = 24.0                                     # cradle outer radius  (ARM_T = 8)
CY    = DEPTH - R_OUT                            # 66  arc centre in Y
CZ    = 50.0                                     # arc centre in Z
LEG_TOP = 90.0                                   # top of the outer leg
FOOT_Z  = CZ - R_OUT                             # 26  bottom of arm
HEAD_Z  = CZ - R_IN                              # 34  top of arm

# ---------------- backplate ----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, False))
)   # X -40..40 , Y 0..5 , Z 0..120

# ---------------- hook arm + cradle (profile in YZ, extruded in X) ----------------
k45 = 0.70710678
hook = (
    cq.Workplane("YZ")
    .moveTo(0, FOOT_Z)
    .lineTo(CY, FOOT_Z)
    .threePointArc((CY + R_OUT * k45, CZ - R_OUT * k45), (DEPTH, CZ))   # outer bend
    .lineTo(DEPTH, LEG_TOP)                                            # outer leg
    .lineTo(DEPTH - ARM_T, LEG_TOP)                                    # leg top face
    .lineTo(DEPTH - ARM_T, CZ)                                         # inner leg
    .threePointArc((CY + R_IN * k45, CZ - R_IN * k45), (CY, HEAD_Z))   # inner bend
    .lineTo(0, HEAD_Z)
    .close()
    .extrude(ARM_W)
    .translate((-ARM_W / 2.0, 0, 0))
)

body = plate.union(hook)

# smooth, strong blend where the arm meets the backplate (top, tension side)
body = body.edges(
    cq.selectors.BoxSelector((-21.0, 4.0, HEAD_Z - 0.5), (21.0, 6.0, HEAD_Z + 0.5))
).fillet(5.0)

# ---------------- 6 mm mounting holes, 80 mm apart ----------------
for z in (PLATE_H / 2.0 - HOLE_SPACING / 2.0, PLATE_H / 2.0 + HOLE_SPACING / 2.0):
    drill = cq.Solid.makeCylinder(
        HOLE_D / 2.0, 14.0, cq.Vector(0, -4.0, z), cq.Vector(0, 1, 0)
    )
    body = body.cut(drill)

result = body
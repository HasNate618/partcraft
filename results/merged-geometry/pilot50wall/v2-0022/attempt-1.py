import cadquery as cq

# ------------------------------------------------------------------ sizes (mm)
PLATE_W, PLATE_H, PLATE_T = 55.0, 72.0, 6.0      # wall plate
CORNER_R = 8.0

POCKET_D     = 0.8                                # adhesive pad recess depth
POCKET_INSET = 4.0
POCKET_W     = PLATE_W - 2 * POCKET_INSET         # 47
POCKET_H     = PLATE_H - 2 * POCKET_INSET         # 64
POCKET_R     = CORNER_R - POCKET_INSET            # 4  -> uniform 4 mm rim

ARM_R   = 5.0                                     # hook rod radius
ARM_Z   = 40.0                                    # height of the arm axis
ARM_END = 30.0                                    # straight run, start of bend
BEND_R  = 14.0                                    # bend radius
BEND_CZ = ARM_Z + BEND_R                          # 54  (bend arc centre height)
TIP_Y   = ARM_END + BEND_R                        # 44  (tip axis, out from wall)
TIP_TOP = 62.0                                    # top of the straight tip
WEB_Y   = 26.0                                    # how far the gusset reaches out
WEB_W   = 10.0                                    # gusset width in X

# ------------------------------------------------------------------ wall plate
plate = (
    cq.Workplane("XY")
    .rect(PLATE_W, PLATE_H)
    .extrude(PLATE_T)
    .edges("|Z").fillet(CORNER_R)
    .rotate((0, 0, 0), (1, 0, 0), 90)             # stand it up in the XZ plane
    .translate((0, PLATE_T, PLATE_H / 2))         # back face at y=0, z=0..72
)

# ------------------------------------------------------------------ straight arm
arm = cq.Workplane().add(
    cq.Solid.makeCylinder(ARM_R, ARM_END, cq.Vector(0, 0, ARM_Z), cq.Vector(0, 1, 0))
)

# ------------------------------------------------------------------ 90 deg bend
torus = cq.Solid.makeTorus(BEND_R, ARM_R)
torus = torus.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90)      # axis -> X
torus = torus.translate(cq.Vector(0, ARM_END, BEND_CZ))
clip = cq.Solid.makeBox(40.0, 60.0, BEND_CZ, cq.Vector(-20.0, ARM_END, 0.0))
bend = cq.Workplane().add(torus.intersect(clip))                       # exact quarter

# ------------------------------------------------------------------ tip + dome
tip = cq.Workplane().add(
    cq.Solid.makeCylinder(ARM_R, TIP_TOP - BEND_CZ,
                          cq.Vector(0, TIP_Y, BEND_CZ), cq.Vector(0, 0, 1))
)
cap = cq.Workplane().add(cq.Solid.makeSphere(ARM_R, cq.Vector(0, TIP_Y, TIP_TOP)))

# ------------------------------------------------------------------ gusset web
web = (
    cq.Workplane("YZ")
    .polyline([
        (PLATE_T, ARM_Z),
        (WEB_Y,   ARM_Z),
        (PLATE_T, ARM_Z - (WEB_Y - PLATE_T)),      # 45 deg self-supporting ramp
    ])
    .close()
    .extrude(WEB_W)
    .translate((-WEB_W / 2, 0, 0))
)

# ------------------------------------------------------------------ body
body = (
    plate
    .union(arm)
    .union(bend)
    .union(tip)
    .union(cap)
    .union(web)
)

# ------------------------------------------------------------------ adhesive recess
pocket = (
    cq.Workplane("XY")
    .rect(POCKET_W, POCKET_H)
    .extrude(1.5)
    .edges("|Z").fillet(POCKET_R)
    .rotate((0, 0, 0), (1, 0, 0), 90)
    .translate((0, POCKET_D, PLATE_H / 2))
)

result = body.cut(pocket).clean()
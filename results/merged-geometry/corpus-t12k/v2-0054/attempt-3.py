import cadquery as cq
import math

PLATE_R = 35.0     # 70 mm backplate
PLATE_T = 5.0
ROD_R   = 4.0      # 8 mm hook body
BEND_R  = 12.0
ARM     = 47.0     # straight arm length from the back face
BALL_R  = 6.0      # 12 mm ball tip
TIP_Y   = 18.0
TIP_Z   = ARM + BEND_R

# ---------------- backplate with rounded rim ----------------
plate = cq.Workplane("XY").circle(PLATE_R).extrude(PLATE_T)
plate = plate.edges(">Z").fillet(2.0).val()

# ---------------- J-hook path in the YZ plane ----------------
mid = (BEND_R * (1 - 1 / math.sqrt(2)), ARM + BEND_R / math.sqrt(2))
end = (BEND_R, ARM + BEND_R)

path = (cq.Workplane("YZ")
        .moveTo(0, 0)
        .lineTo(0, ARM)
        .threePointArc(mid, end)
        .lineTo(TIP_Y, TIP_Z))

hook = cq.Workplane("XY").circle(ROD_R).sweep(path).val()

ball = cq.Solid.makeSphere(BALL_R).translate(cq.Vector(0, TIP_Y, TIP_Z))

# ---------------- revolved fillet at the rod / plate junction ----------------
f = 2.0
r0 = ROD_R
rc = ROD_R + f
zc = PLATE_T + f
s = 1 / math.sqrt(2)
ring_profile = (cq.Workplane("XZ")
                .moveTo(r0, zc)
                .threePointArc((rc - f * s, zc - f * s), (rc, PLATE_T))
                .lineTo(r0, PLATE_T)
                .close())
ring = ring_profile.revolve(360, (0, 0, 0), (0, 0, 1)).val()

part = plate.fuse(hook, ball, ring).clean()

# ---------------- two 4 mm screw holes ----------------
for y in (22.0, -22.0):
    hole = cq.Solid.makeCylinder(2.0, PLATE_T + 2.0, cq.Vector(0, y, -1.0), cq.Vector(0, 0, 1))
    part = part.cut(hole)

result = part
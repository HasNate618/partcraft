import cadquery as cq
import math

def bb(s):
    b = s.BoundingBox()
    return "(%.2f..%.2f, %.2f..%.2f, %.2f..%.2f)" % (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)

PLATE_R, PLATE_T, ROD_R, BEND_R, ARM, BALL_R, TIP_Y = 35.0, 5.0, 4.0, 12.0, 47.0, 6.0, 18.0
TIP_Z = ARM + BEND_R

plate = cq.Workplane("XY").circle(PLATE_R).extrude(PLATE_T)
plate = plate.edges(">Z").fillet(2.0).val()

mid = (BEND_R * (1 - 1 / math.sqrt(2)), ARM + BEND_R / math.sqrt(2))
end = (BEND_R, ARM + BEND_R)
path = (cq.Workplane("YZ").moveTo(0, 0).lineTo(0, ARM)
        .threePointArc(mid, end).lineTo(TIP_Y, TIP_Z))
hook = cq.Workplane("XY").circle(ROD_R).sweep(path).val()

ball = cq.Solid.makeSphere(BALL_R).translate(cq.Vector(0, TIP_Y, TIP_Z))

f = 2.0
r0 = ROD_R
rc = ROD_R + f
zc = PLATE_T + f
s = 1 / math.sqrt(2)
ring = (cq.Workplane("XZ").moveTo(r0, zc)
        .threePointArc((rc - f * s, zc - f * s), (rc, PLATE_T))
        .lineTo(r0, PLATE_T).close()).revolve(360, (0, 0, 0), (0, 0, 1)).val()

fused = plate.fuse(hook, ball, ring)

msg = ("plate %s %s | hook %s %s | ball %s %s | ring %s %s | fused solids %d"
       % (type(plate).__name__, bb(plate), type(hook).__name__, bb(hook),
          type(ball).__name__, bb(ball), type(ring).__name__, bb(ring),
          len(fused.Solids())))
raise ValueError(msg)
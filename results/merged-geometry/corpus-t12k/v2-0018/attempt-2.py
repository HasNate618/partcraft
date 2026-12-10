import cadquery as cq

PLATE_W = 44.0   # width of wall plate (Y)
PLATE_H = 72.0   # height of wall plate (Z)
PLATE_T = 10.0   # thickness off the wall (X)
ARM_W   = 30.0   # thickness of the hook arm (Y)

# ---------------- wall plate ----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_T, PLATE_W, PLATE_H)
    .translate((PLATE_T / 2.0, 0, PLATE_H / 2.0))
    .edges("|X")
    .fillet(6.0)
)

# ---------------- hook arm, planar profile in XZ ----------------
# u = distance out from wall, v = height.  All arc/line junctions are tangent.
arm = (
    cq.Workplane("XZ")
    .moveTo(0, 20)
    .lineTo(10, 21)
    .lineTo(32, 22)
    .lineTo(48, 22)
    .threePointArc((69.21, 30.79), (78, 52))   # outer radius of the upturn
    .lineTo(78, 64)
    .threePointArc((69, 73), (60, 64))         # rounded tip
    .lineTo(60, 52)
    .threePointArc((56.49, 43.51), (48, 40))   # inner radius of the upturn
    .lineTo(32, 40)
    .lineTo(10, 43)
    .lineTo(0, 44)
    .close()
    .extrude(ARM_W)
)

# centre the arm extrusion on Y no matter which way it grew
bb = arm.val().BoundingBox()
arm = arm.translate((0, -(bb.ymin + bb.ymax) / 2.0, 0))

hook = plate.union(arm)

# soften the step where the arm grows out of the plate
hook = hook.edges(
    cq.selectors.BoxSelector((9.4, -16, 19), (10.6, 16, 45))
).fillet(2.5)

# ---------------- wall fixings: 2 x countersunk holes ----------------
cutters = []
for z in (12.0, 56.0):
    cutters.append(
        cq.Solid.makeCylinder(2.2, 14.0, cq.Vector(-2, 0, z), cq.Vector(1, 0, 0))
    )
    cutters.append(
        cq.Solid.makeCone(4.4, 0.2, 4.2, cq.Vector(0, 0, z), cq.Vector(1, 0, 0))
    )

result = hook
for c in cutters:
    result = result.cut(c)

result = result.clean()
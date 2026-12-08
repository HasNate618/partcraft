import cadquery as cq

# Wall hook plate for keys, screws straight into a stud.
# Plate: 32 mm wide x 75 mm tall x 6 mm thick, rounded corners.
# One countersunk screw hole near the top for a #8 wood screw.
# J-hook: 8 mm diameter peg sticking out 28 mm, tip rising 16 mm with rounded ends.

W, H, T = 32.0, 75.0, 6.0
HOOK_R = 4.0
PEG_LEN = 28.0
TIP_RISE = 16.0
HOOK_Z = 20.0
SCREW_Z = 62.0
SCREW_R = 2.25
CSK_R = 4.5

plate = (
    cq.Workplane("XZ")
    .moveTo(0, H / 2)
    .rect(W, H)
    .extrude(-T)
)
plate = plate.edges("|Y").fillet(6.0)

peg = cq.Solid.makeCylinder(HOOK_R, PEG_LEN + 2, cq.Vector(0, -2, HOOK_Z), cq.Vector(0, 1, 0))
elbow = cq.Solid.makeSphere(HOOK_R, cq.Vector(0, PEG_LEN - HOOK_R, HOOK_Z), angleDegrees1=-90)
tip = cq.Solid.makeCylinder(HOOK_R, TIP_RISE, cq.Vector(0, PEG_LEN - HOOK_R, HOOK_Z), cq.Vector(0, 0, 1))
tip_cap = cq.Solid.makeSphere(HOOK_R, cq.Vector(0, PEG_LEN - HOOK_R, HOOK_Z + TIP_RISE), angleDegrees1=-90)

result = plate.union(cq.Workplane(obj=peg))
result = result.union(cq.Workplane(obj=elbow))
result = result.union(cq.Workplane(obj=tip))
result = result.union(cq.Workplane(obj=tip_cap))

pilot = cq.Solid.makeCylinder(SCREW_R, T + 4, cq.Vector(0, -T - 2, SCREW_Z), cq.Vector(0, 1, 0))
csk = cq.Solid.makeCone(CSK_R, SCREW_R, CSK_R - SCREW_R, cq.Vector(0, 0, SCREW_Z), cq.Vector(0, -1, 0))
result = result.cut(cq.Workplane(obj=pilot)).cut(cq.Workplane(obj=csk))

bb = result.val().BoundingBox()
print("bbox: %.2f x %.2f x %.2f mm" % (bb.xlen, bb.ylen, bb.zlen))
print("min (%.2f, %.2f, %.2f)  max (%.2f, %.2f, %.2f)" % (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax))
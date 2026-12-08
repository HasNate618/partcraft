import cadquery as cq

path = (
    cq.Workplane("YZ")
    .moveTo(0, 8)
    .lineTo(0, 45)
    .threePointArc((5.272, 57.728), (18, 63))
    .lineTo(18, 68)
)
arm = cq.Workplane("XY", origin=(0, 0, 8)).circle(11).sweep(path)
print("arm valid:", arm.val().isValid(), "bbox:", arm.val().BoundingBox())
result = arm
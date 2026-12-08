import cadquery as cq

# straight arm section
straight = cq.Solid.makeCylinder(11, 37, cq.Vector(0, 0, 8), cq.Vector(0, 0, 1))

# quarter-torus bend: revolve a radius-11 circle (centered at arm axis) 90 deg
# about the axis line y=18, z=45 (parallel to X). Profile plane z=45 contains both.
bend = (
    cq.Workplane("XY", origin=(0, 0, 45))
    .circle(11)
    .revolve(90, (-1, 18, 0), (1, 18, 0))
)
print("bend valid:", bend.val().isValid(), "bbox:", bend.val().BoundingBox())
result = straight.fuse(bend.val())
print("fused valid:", result.isValid())
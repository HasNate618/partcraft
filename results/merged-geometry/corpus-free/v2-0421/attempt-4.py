import cadquery as cq

base = (
    cq.Workplane("XY")
    .rect(200.0, 170.0)
    .extrude(12.0)
    .edges("|Z").fillet(24.0)
    .edges(">Z").fillet(4.0)
    .edges("<Z").fillet(2.0)
)

post = (
    cq.Workplane("XY")
    .workplane(offset=4.0).center(0.0, 0.0).ellipse(34.0, 27.0)
    .workplane(offset=41.0).center(0.0, -2.5).ellipse(26.0, 19.0)
    .workplane(offset=268.0 - 45.0).center(0.0, -16.0).ellipse(20.0, 15.0)
    .loft()
)

print("post type", type(post.val()), "solids", len(post.solids().vals()))
result = post
import cadquery as cq

# Pen cup: outer cylinder with hollowed top, rounded bottom edge and lip
outer_d = 72.0
height = 100.0
wall = 3.2
base = 5.0

outer_r = outer_d / 2.0
inner_r = outer_r - wall

# Outer body
body = cq.Workplane("XY").circle(outer_r).extrude(height)

# Hollow the cup out from the top, leaving a solid base
cavity = (
    cq.Workplane("XY")
    .workplane(offset=base)
    .circle(inner_r)
    .extrude(height)  # extends past top to guarantee clean cut
)
body = body.cut(cavity)

# Small chamfer/fillet on the bottom outer edge (sits flat on desk)
solid = body.val()
solid = solid.fillet(1.5, [
    e for e in solid.Edges()
    if abs(e.Center().z) < 1e-6 and e.Length() > 100.0
])

# Round the rim of the cup so it feels nice in the hand
solid = solid.fillet(0.8, [
    e for e in solid.Edges()
    if abs(e.Center().z - height) < 1e-6
])

result = cq.Workplane("XY").add(solid)
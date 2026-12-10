import cadquery as cq

# ------------------------------------------------------------------
# Profile in the XZ plane:  x = radius, z = height  (revolved about Z)
# ------------------------------------------------------------------
pts = [
    (0.0, 0.0),     # bottom centre
    (36.0, 0.0),    # flat base edge
    (38.0, 2.0),    # elephant-foot chamfer
    (52.0, 92.0),   # outer taper
    (54.0, 100.0),  # flared lip
    (50.5, 100.0),  # rim top, inner edge  (3.5 mm rim)
    (48.5, 92.0),   # inner flare, parallel to outside
    (34.8, 4.0),    # inner wall (uniform 3.5 mm) down to floor
    (0.0, 4.0),     # inner floor centre, 4 mm thick base
]

body = (
    cq.Workplane("XZ")
    .moveTo(*pts[0])
    .polyline(pts[1:])
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# soften the rim so nothing chips and it feels nice in the hand
body = body.faces(">Z").edges().fillet(1.5)

# ------------------------------------------------------------------
# Drainage: one central hole + four around it
# ------------------------------------------------------------------
centre_hole = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(4.5)
    .extrude(10.0)
)

ring_holes = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints([(23, 0), (0, 23), (-23, 0), (0, -23)])
    .circle(3.0)
    .extrude(10.0)
)

result = body.cut(centre_hole).cut(ring_holes)
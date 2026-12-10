import cadquery as cq

# ---- profile in the XZ plane (r, z), revolved about global Z ----
pts = [
    (0.0, 0.0),      # centre of base
    (30.0, 0.0),     # outer bottom radius 30 (60 mm dia)
    (40.0, 74.0),    # outer wall, taper out to ~80 mm dia at top
    (38.6, 75.0),    # chamfered top outer edge
    (36.4, 75.0),    # flat rim (2.2 mm wide)
    (26.94, 5.0),    # inner wall down to floor level (floor 5 mm)
    (0.0, 5.0),      # inner floor
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# soften the inner floor / wall junction so soil does not lodge there
inner_edge = body.edges(cq.selectors.NearestToPointSelector((26.94, 0, 5.0)))
body = body.fillet(1.5, inner_edge)

# ---- recessed base: leaves a contact foot ring, lets the pot breathe ----
body = body.cut(
    cq.Workplane("XY").workplane(offset=-1.0).circle(20.0).extrude(3.0)
)

# ---- drainage: central hole + three satellite holes ----
body = body.cut(
    cq.Workplane("XY").workplane(offset=-1.0).circle(4.0).extrude(9.0)
)

sat = [
    (13.0, 0.0),
    (13.0 * cq.math.cos(2.0944), 13.0 * cq.math.sin(2.0944)),
    (13.0 * cq.math.cos(4.1888), 13.0 * cq.math.sin(4.1888)),
]
body = body.cut(
    cq.Workplane("XY").workplane(offset=-1.0).pushPoints(sat).circle(2.0).extrude(9.0)
)

result = body
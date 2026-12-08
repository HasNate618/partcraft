import cadquery as cq

# VESA adapter plate: 100x100 bracket pattern -> 75x75 monitor pattern
# Plate 110x110x5 mm, rounded corners, M4 clearance holes (4.5 mm)
# Outer holes counterbored on the monitor side so screw heads clear the monitor.

plate = 116.0          # overall plate size (mm) — widened so counterbores
                       # keep >3 mm of wall to the plate edge
th = 5.0               # plate thickness (mm)
outer_p = 100.0        # VESA 100x100 pattern (bolts to big bracket)
inner_p = 75.0         # VESA 75x75 pattern (bolts to small monitor)
hole_d = 4.5           # M4 clearance
cb_d = 8.5             # counterbore diameter for outer screw heads
cb_depth = 3.0         # counterbore depth
corner_r = 8.0         # corner fillet radius

half_o = outer_p / 2.0
half_i = inner_p / 2.0

outer_pts = [(x, y) for x in (-half_o, half_o) for y in (-half_o, half_o)]
inner_pts = [(x, y) for x in (-half_i, half_i) for y in (-half_i, half_i)]

result = (
    cq.Workplane("XY")
    .box(plate, plate, th, centered=(True, True, False))
    .edges("|Z")
    .fillet(corner_r)
    # through holes, both patterns
    .faces(">Z")
    .workplane()
    .pushPoints(outer_pts + inner_pts)
    .hole(hole_d)
    # counterbores on the outer (bracket-side) holes, from the top face
    .faces(">Z")
    .workplane()
    .pushPoints(outer_pts)
    .cboreHole(hole_d, cb_d, cb_depth)
    # light chamfer on top and bottom perimeter edges for print/deburr friendliness
    .edges("%CIRCLE or >Z or <Z")
)

# gentle chamfer only on the outer boundary edges (skip hole edges)
result = (
    cq.Workplane("XY")
    .box(plate, plate, th, centered=(True, True, False))
    .edges("|Z")
    .fillet(corner_r)
    .faces(">Z")
    .workplane()
    .pushPoints(outer_pts + inner_pts)
    .hole(hole_d)
    .faces(">Z")
    .workplane()
    .pushPoints(outer_pts)
    .cboreHole(hole_d, cb_d, cb_depth)
    .edges(">Z or <Z")
    .chamfer(0.6)
)
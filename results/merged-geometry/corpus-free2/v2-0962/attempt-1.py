import cadquery as cq

# Shaft collar with two opposed spanner flats
shaft_d = 10.0          # bore for a 10 mm shaft
od = 24.0               # outside diameter
height = 12.0           # collar height
across_flats = 20.0     # spanner size across the two flats

# Main ring
collar = (
    cq.Workplane("XY")
    .circle(od / 2)
    .extrude(height)
    .faces(">Z")
    .workplane()
    .hole(shaft_d)
)

# Two parallel flats, one on each side of the outside diameter
flat_depth = (od - across_flats) / 2  # material removed per side
for side in (1, -1):
    cutter = (
        cq.Workplane("XY")
        .box(od * 1.3, flat_depth + 2.0, height + 2.0)
        .translate((0, side * (across_flats / 2 + (flat_depth + 2.0) / 2), height / 2))
    )
    collar = collar.cut(cutter)

# Radial set-screw hole, clear of the two flats
set_hole = (
    cq.Workplane("YZ")
    .circle(2.5)
    .extrude(od / 2 + 1.0)
)
collar = collar.cut(set_hole)

result = collar
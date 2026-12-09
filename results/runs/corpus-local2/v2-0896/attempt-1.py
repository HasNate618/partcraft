import cadquery as cq

# Thick washer-style spacer for an M8 bolt
outer_d = 24.0      # outer diameter
inner_d = 8.4       # bore, M8 clearance
height = 12.0       # thick, spacer height
cham = 0.8          # edge break for print quality

result = (
    cq.Workplane("XY")
    .circle(outer_d / 2)
    .circle(inner_d / 2)
    .extrude(height)
)

# Break all circular edges (outer rim + bore lips), leaving it watertight
result = result.edges("%CIRCLE").chamfer(cham)
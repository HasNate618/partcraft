import cadquery as cq

# Dimensions (mm)
bore_d = 10.0
barrel_od = 16.0
barrel_len = 15.0
flange_od = 30.0
flange_t = 3.0
bolt_circle_d = 24.0
bolt_hole_d = 3.0

total_h = barrel_len + flange_t

# Flange at the bottom (z = 0..3), barrel above it (z = 3..18)
flange = cq.Workplane("XY").circle(flange_od / 2).extrude(flange_t)
barrel = (
    cq.Workplane("XY")
    .workplane(offset=flange_t)
    .circle(barrel_od / 2)
    .extrude(barrel_len)
)
part = flange.union(barrel)

# Central through bore
part = part.faces(">Z").workplane(origin=(0, 0, 0)).circle(bore_d / 2).cutThruAll()

# Four bolt holes through the flange, on a 24 mm bolt circle
part = (
    part.faces("<Z")
    .workplane(origin=(0, 0, 0))
    .polarArray(bolt_circle_d / 2, 0, 360, 4)
    .circle(bolt_hole_d / 2)
    .cutThruAll()
)

result = part
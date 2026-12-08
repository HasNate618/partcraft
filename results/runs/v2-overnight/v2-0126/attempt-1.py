import cadquery as cq

# Hose adapter for 63 mm flexible duct
# - 30 mm long body, 63 mm bore
# - three barbed rings, crest diameters 65 / 66.5 / 68 mm
# - 90 mm square flange, 5 mm thick, 4 mm corner radius
# - four 4.2 mm screw holes on 80 mm pitch (centres at +/-40, +/-40)

bore_r = 31.5          # 63 mm bore
body_r = 32.0          # 64 mm body OD (1 mm wall under barbs)
L = 30.0               # body length
flange_t = 5.0         # flange thickness
flange = 90.0          # flange square size
corner_r = 4.0         # flange corner radius
hole_d = 4.2           # screw hole diameter
pitch = 80.0           # screw hole pitch (square pattern)

# Barbs: gentle ramp on the insertion (top) side, steep shoulder on flange side.
# (radius, z) outer contour, revolved about Z.
pts = [
    (0, 0),
    (body_r, 0),
    (body_r, 7),          # barb 1 ramp start
    (32.5, 11),           # barb 1 crest 65 mm dia
    (body_r, 11),         # steep shoulder
    (body_r, 13),         # barb 2 ramp start
    (33.25, 17),          # barb 2 crest 66.5 mm dia
    (body_r, 17),
    (body_r, 19),         # barb 3 ramp start
    (34.0, 23),           # barb 3 crest 68 mm dia
    (body_r, 23),
    (body_r, 29),
    (31.0, 30),           # 1 mm lead-in chamfer at free end
    (0, 30),
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

fl = (
    cq.Workplane("XY")
    .box(flange, flange, flange_t, centered=(True, True, False))
    .edges("|Z")
    .fillet(corner_r)
)

result = body.union(fl)

# 63 mm bore through everything
result = result.cut(
    cq.Workplane("XY").workplane(offset=-1).circle(bore_r).extrude(L + 2)
)

# Four screw holes on 80 mm pitch
h = pitch / 2.0
result = (
    result.faces(">Z").workplane(origin=(0, 0, 0))
    .pushPoints([(h, h), (-h, h), (h, -h), (-h, -h)])
    .hole(hole_d)
)

print(result.val().isValid(), result.val().BoundingBox().zlen)
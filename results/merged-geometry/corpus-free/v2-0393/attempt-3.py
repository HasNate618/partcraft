import cadquery as cq

GAP_T, GAP_B = 62.0, 56.0
SKIRT_H, OUTER_X, DEPTH_Y, PLATE_T = 45.0, 69.0, 112.0, 8.0

body = cq.Workplane("XY").box(2*OUTER_X, DEPTH_Y, SKIRT_H + PLATE_T)
body = body.translate((0, 0, (PLATE_T - SKIRT_H)/2.0))
body = body.edges("|Z").fillet(8.0)

chan = (cq.Workplane("XZ")
        .polyline([(-GAP_T, PLATE_T+15), (GAP_T, PLATE_T+15),
                   (GAP_B, -SKIRT_H-15), (-GAP_B, -SKIRT_H-15)])
        .close().extrude(DEPTH_Y, both=True))
body = body.cut(chan)

for yy in (-28.0, 0.0, 28.0):
    for sgn in (1, -1):
        body = body.cut(cq.Workplane("XY").box(34, 4, 33)
                        .translate((sgn*66, yy, -28.5)))

result = body
print("saddle solids:", result.solids().size())
import cadquery as cq

W = 120.0  # width across the tablet (X)

# Side profile in (y, z):  y = depth backwards, z = up
outer = [
    (-12, 0),    # front bottom of the lip
    (88, 0),     # back bottom
    (88, 113),   # back top
    (80, 113),   # top front (8 mm top land)
    (18, 6),     # bottom of the inclined back-rest face
    (0, 6),      # tablet seat ledge (18 mm wide)
    (0, 24),     # lip inner face
    (-12, 24),   # lip top
]

# Hollowing pockets (3 mm walls), open at both X ends
lip_pocket = [(-9, 6), (-3, 6), (-3, 21), (-9, 21)]
back_pocket = [(21.48, 6), (85, 6), (85, 110), (82.91, 110)]


def prism(pts, x0, length):
    return cq.Workplane("YZ", origin=(x0, 0, 0)).polyline(pts).close().extrude(length)


result = prism(outer, 0, W)
result = result.cut(prism(lip_pocket, -1, W + 2))
result = result.cut(prism(back_pocket, -1, W + 2))

# soft edges: round the lip top rim, chamfer the floor edge
result = result.edges(
    cq.selectors.BoxSelector((-2, -13, 23.5), (W + 2, 1, 24.5))
).fillet(1.5)
result = result.faces("<Z").edges().chamfer(1.0)

# recesses for self-adhesive rubber feet (on the underside)
for fx in (16, W - 16):
    for fy in (8, 80):
        pad = (
            cq.Workplane("XY", origin=(0, 0, -1))
            .center(fx, fy)
            .circle(5)
            .extrude(2.2)
        )
        result = result.cut(pad)
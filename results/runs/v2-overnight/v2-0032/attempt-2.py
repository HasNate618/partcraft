import cadquery as cq

# ---- Stepped bookend pair (all dimensions in mm) ----
# Each bookend: overall length 90 (15 mm base run + three 25 mm treads),
# height 90 (three 30 mm risers), depth 60, hollow shell with 8 mm walls
# (open bottom), 1.5 mm grip ribs across the inner (book-facing) step faces,
# 4 mm chamfers on all outer edges, 20 mm finger hole through the tallest step.

L, D, H = 90.0, 60.0, 90.0     # length, depth, height
tread, riser = 25.0, 30.0      # step tread / riser
wall = 8.0                     # shell thickness
cham = 4.0                     # outer edge chamfer
rib = 1.5                      # grip rib protrusion
hole_d = 20.0                  # finger hole diameter

# Stepped profile in XZ plane (x = length, z = height), extruded along Y
pts = [(0, 0), (L, 0), (L, H),
       (L - tread, H), (L - tread, H - riser),
       (L - 2 * tread, H - riser), (L - 2 * tread, H - 2 * riser),
       (L - 3 * tread, H - 2 * riser), (0, H - 2 * riser)]

body = (cq.Workplane("XZ")
        .polyline(pts).close()
        .extrude(D)
        .translate((0, D, 0)))          # occupies x 0..90, y 0..60, z 0..90

# 4 mm chamfer on all outer edges
body = body.edges().chamfer(cham)

# Hollow it out: 8 mm shell, open bottom
body = body.faces("<Z").shell(-wall)

# 1.5 mm grip ribs across the inner (book-facing) riser faces, full depth
rib_tall = (cq.Workplane("XY")
            .box(rib, D, 4.0)
            .translate((L - tread - rib / 2, D / 2, H - riser / 2)))
rib_mid = (cq.Workplane("XY")
           .box(rib, D, 4.0)
           .translate((L - 2 * tread - rib / 2, D / 2, H - 1.5 * riser)))
body = body.union(rib_tall).union(rib_mid)

# 20 mm finger hole through the tallest step's end wall
cutter = (cq.Workplane("YZ", origin=(L - wall - 5, D / 2, H - riser))
          .circle(hole_d / 2)
          .extrude(wall + 10))
body = body.cut(cutter)

# Mirrored pair placed back-to-back: left bookend (tall end at x=-90, book
# side facing +X) and right bookend (tall end at x=-90, book side facing -X).
# Their tall end walls coincide at x=-90 and fuse into one connected solid.
left = body.mirror("YZ")                  # spans x -90..0
right = body.translate((-2 * L, 0, 0))    # spans x -180..-90

result = left.union(right)
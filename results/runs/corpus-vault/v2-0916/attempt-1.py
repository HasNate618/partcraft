import cadquery as cq

# ---------- parameters (mm) ----------
PIPE_OD    = 25.0        # pipe outside diameter -> clamp bore
WALL       = 4.0         # clamp wall thickness
WIDTH      = 30.0        # width of each clamp half (along the pipe axis)
R_IN       = PIPE_OD / 2.0        # 12.5
R_OUT      = R_IN + WALL          # 16.5
FLANGE_L   = 40.0        # each mounting flange reaches 40 mm from the pipe axis
FLANGE_T   = WALL        # 4 mm thick
HOLE_D     = 4.0
HOLE_PITCH = 50.0        # bolt-hole centres 50 mm apart
HINGE_T    = 3.0         # living-hinge web thickness
SLIT       = 1.5         # split gap between the two halves

# ---------- ring: 25 mm bore, 4 mm wall, 30 mm wide, pipe axis along Y ----------
ring = (cq.Workplane("XY")
        .circle(R_OUT)
        .circle(R_IN)
        .extrude(WIDTH)
        .translate((0, 0, -WIDTH / 2.0))
        .rotate((0, 0, 0), (1, 0, 0), 90))

# ---------- mounting flange plate (bottom, 4 mm thick) ----------
plate = (cq.Workplane("XY")
         .box(2 * FLANGE_L, WIDTH, FLANGE_T)
         .translate((0, 0, -R_OUT + FLANGE_T / 2.0)))

body = ring.union(plate)

# ---------- two Ø4 bolt holes, 50 mm apart ----------
holes = (cq.Workplane("XY")
         .pushPoints([(-HOLE_PITCH / 2.0, 0), (HOLE_PITCH / 2.0, 0)])
         .circle(HOLE_D / 2.0)
         .extrude(FLANGE_T + 4)
         .translate((0, 0, -R_OUT - 2)))
body = body.cut(holes)

# ---------- split slit: separates the two halves ----------
slit = cq.Workplane("XY").box(SLIT, WIDTH + 4, 2 * R_OUT + 12)
body = body.cut(slit)

# ---------- 3 mm living hinge across the crown ----------
hinge = (cq.Workplane("XY")
         .circle(R_OUT - 1.0)
         .circle(R_IN)
         .extrude(WIDTH)
         .translate((0, 0, -WIDTH / 2.0))
         .rotate((0, 0, 0), (1, 0, 0), 90)
         .intersect(cq.Workplane("XY").box(16, WIDTH + 2, 20).translate((0, 0, 8))))
body = body.union(hinge)

# ---------- stand the part on its flange ----------
result = body.translate((0, 0, R_OUT))
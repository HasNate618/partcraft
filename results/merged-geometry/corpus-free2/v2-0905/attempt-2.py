import cadquery as cq

# ---------------- parameters (mm) ----------------
BORE_R   = 10.3      # bore radius  (pipe O20 -> O20.6 bore, 0.3 mm radial clearance)
RING_OR  = 16.5      # outside radius of the clamp ring
RING_W   = 9.0       # ring width along the pipe axis (Y)
CZ       = 20.0      # bore axis height above the bed
MOUTH_HW = 9.6       # half width of the snap mouth (0.5 mm interference per lip)
MOUTH_Z0 = 18.0      # mouth cut floor (lies inside the bore void -> no flat face)
TOP_Z    = 31.0      # flat top of the two snap lips

PLATE_T  = 6.0       # mounting tab thickness
PLATE_X0 = -32.0
PLATE_X1 = 14.0
PLATE_W  = 18.0      # tab width across Y

HOLE_X   = -24.0
HOLE_D   = 5.5       # M5 clearance hole
CB_D     = 9.5       # counterbore for the screw head
CB_DEPTH = 2.5

# ---------------- clamp ring (annulus, pipe axis = Y) ----------------
ring = (
    cq.Workplane("XZ")
      .center(0, CZ)
      .circle(RING_OR)
      .circle(BORE_R)
      .extrude(RING_W / 2.0, both=True)
)

# snap mouth: vertical thru-cut that opens the C and forms the two lips
mouth = (
    cq.Workplane("XY")
      .box(2 * MOUTH_HW, RING_W + 4.0, 40.0)
      .translate((0.0, 0.0, MOUTH_Z0 + 20.0))
)
ring = ring.cut(mouth)

# lead-in ramps on the inner top of both lips (helps press the pipe in)
for s in (1.0, -1.0):
    ring = ring.cut(
        cq.Workplane("XZ")
          .polyline([(s * MOUTH_HW, TOP_Z - 1.2),
                     (s * (MOUTH_HW + 1.3), TOP_Z),
                     (s * MOUTH_HW, TOP_Z)])
          .close()
          .extrude(RING_W, both=True)
    )

# flat top on the two lips (kills the knife edge where mouth meets OD)
ring = ring.cut(
    cq.Workplane("XY")
      .box(80.0, RING_W + 4.0, 40.0)
      .translate((0.0, 0.0, TOP_Z + 20.0))
)

# ---------------- mounting tab ----------------
plate = (
    cq.Workplane("XY")
      .box(PLATE_X1 - PLATE_X0, PLATE_W, PLATE_T)
      .translate(((PLATE_X1 + PLATE_X0) / 2.0, 0.0, PLATE_T / 2.0))
)

part = plate.union(ring)

# ---------------- screw hole ----------------
hole = (
    cq.Workplane("XY")
      .center(HOLE_X, 0.0)
      .circle(HOLE_D / 2.0)
      .extrude(PLATE_T + 2.0)
      .translate((0.0, 0.0, -1.0))
)
cbore = (
    cq.Workplane("XY")
      .center(HOLE_X, 0.0)
      .circle(CB_D / 2.0)
      .extrude(CB_DEPTH + 1.0)
      .translate((0.0, 0.0, PLATE_T - CB_DEPTH))
)
part = part.cut(hole).cut(cbore)

result = part
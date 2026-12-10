import cadquery as cq

# ---------------- parameters (mm) ----------------
PIPE_D   = 15.0
CLEAR    = 0.3                      # radial clearance per side in the seat
R_IN     = PIPE_D / 2 + CLEAR       # 7.80
WALL     = 3.0
R_OUT    = R_IN + WALL              # 10.80
RING_W   = 12.0                     # clip width along the pipe axis

PLATE_T  = 3.0                      # back plate thickness (sits on the wall)
PLATE_W  = 22.0
PLATE_H  = 38.0

CX       = 12.0                     # pipe / ring centre distance from wall face
SCREW_Z  = 13.5                     # screw positions above / below the pipe
R_HOLE   = 2.25                     # M4 clearance
R_CS     = 4.0                      # countersink head radius
CS_H     = 1.75                     # countersink depth (90 deg)

# ---------------- ring (C-clip) ----------------
ring = (cq.Workplane("XY")
        .center(CX, 0)
        .circle(R_OUT)
        .extrude(RING_W / 2, both=True))

bore = (cq.Workplane("XY")
        .center(CX, 0)
        .circle(R_IN)
        .extrude(RING_W / 2 + 1, both=True))
ring = ring.cut(bore)

# snap mouth on the +X side: narrow (14 mm) at the seat, flared lead-in outside
mouth_pts = [(10, -6.9), (15, -6.9), (21, -9.6), (26, -9.6),
             (26, 9.6), (21, 9.6), (15, 6.9), (10, 6.9)]
mouth = (cq.Workplane("XY")
         .polyline(mouth_pts).close()
         .extrude(RING_W / 2 + 1, both=True))
ring = ring.cut(mouth)

# stand the ring up: pipe axis along Y
ring = ring.rotate((0, 0, 0), (1, 0, 0), 90)

# ---------------- back plate ----------------
plate = (cq.Workplane("YZ")
         .rect(PLATE_W, PLATE_H)
         .extrude(PLATE_T))
plate = plate.edges("|X").fillet(5.0)

# ---------------- screw holes (2x M4 csk) ----------------
holes = []
for zc in (SCREW_Z, -SCREW_Z):
    pin = (cq.Workplane("YZ").center(0, zc)
           .workplane(offset=-1.0).circle(R_HOLE).extrude(PLATE_T + 2.0))
    cs = (cq.Workplane("YZ").center(0, zc)
          .workplane(offset=PLATE_T).circle(R_CS)
          .workplane(offset=-CS_H).circle(R_HOLE).loft())
    holes.append(pin.union(cs))

result = plate.union(ring)
for h in holes:
    result = result.cut(h)

result = result.clean()
import cadquery as cq

# ---------------- parameters (mm) ----------------
L       = 60.0     # length along the wall (across the pipe)
W       = 30.0     # width along the pipe axis
FT      = 12.0     # body / flange depth (where the screws sit)
PIPE_D  = 20.0
CLR     = 0.3      # clearance so the pipe drops/slides in
R_IN    = PIPE_D / 2.0 + CLR     # 10.3 channel radius
WALL    = 4.0                    # wall around the channel
R_OUT   = R_IN + WALL            # 14.3 arch outer radius
CROWN   = R_IN + R_OUT           # 24.6 overall height
HOLE_D  = 4.0
HOLE_SP = 40.0
CSK_D   = 8.0

# ---------------- body / flange ----------------
body = cq.Workplane("XY").box(L, W, FT, centered=(True, True, False))

# ---------------- arch that wraps the pipe ----------------
arch = (cq.Workplane("XZ")
        .moveTo(0, R_IN)
        .circle(R_OUT)
        .extrude(W / 2.0, both=True))
keep = (cq.Workplane("XY")
        .box(L + 20, W + 20, CROWN, centered=(True, True, False))
        .translate((0, 0, FT)))
body = body.union(arch.intersect(keep))

# ---------------- pipe channel (half round + open bottom) ----------------
chan = (cq.Workplane("XZ")
        .moveTo(0, R_IN)
        .circle(R_IN)
        .extrude(W / 2.0, both=True))
slot = (cq.Workplane("XY")
        .box(2 * R_IN, W + 20, R_IN + 4, centered=(True, True, False))
        .translate((0, 0, -2)))
body = body.cut(chan).cut(slot)

# ---------------- 4 mm screw holes, 40 mm apart ----------------
pts = [(-HOLE_SP / 2.0, 0), (HOLE_SP / 2.0, 0)]
body = body.cut(cq.Workplane("XY").pushPoints(pts).circle(HOLE_D / 2.0).extrude(FT + 5))

# countersinks (90 deg, for M4 flat head)
for x in (-HOLE_SP / 2.0, HOLE_SP / 2.0):
    csk = (cq.Workplane("XY")
           .workplane(offset=FT)
           .circle(CSK_D / 2.0)
           .workplane(offset=-(CSK_D - HOLE_D) / 2.0)
           .circle(HOLE_D / 2.0)
           .loft())
    body = body.cut(csk.translate((x, 0, 0)))

# ---------------- rounding ----------------
# rounded ends / corners of the body
body = body.edges("|Z").filter(lambda e: abs(e.Center().x) > 25.0).fillet(4.0)

# soft blend where the arch meets the flange top (concave fillet)
junc = body.edges("|Y").filter(
    lambda e: abs(e.Center().z - FT) < 0.01 and abs(e.Center().x) < 20.0)
body = body.fillet(2.0, junc)

# round the outer top edges of the flange
top_edges = body.faces(">Z").edges().filter(
    lambda e: abs(e.Center().x) > 25.0 or abs(e.Center().y) > 12.0)
body = body.fillet(1.5, top_edges)

# soften the channel entry edges so the clamp slides onto the pipe
entry = body.faces("<Z").edges().filter(lambda e: abs(e.Center().x) < 20.0)
body = body.fillet(1.0, entry)

result = body
import cadquery as cq
from math import tan, radians, sin, cos, pi

# ---------------- parameters (mm) ----------------
PITCH      = 1.5          # thread pitch (M20 x 1.5)
THREAD_LEN = 18.0         # length of the threaded body
R_APEX     = 10.0         # theoretical sharp-V apex radius -> 30 deg flanks
R_CREST    = 9.85         # truncated crest radius (major dia 19.7)
R_ROOT     = 9.05         # profile root radius
R_CORE     = 9.10         # core cylinder radius (visible thread root)
R_BURY     = 8.60         # profile bottom, buried inside the core
FLANK      = tan(radians(30.0))

HEAD_R     = 13.0         # 26 mm dia knurled head
HEAD_H     = 12.0

SLOT_W     = 1.6          # flat screwdriver slot width
SLOT_DEPTH = 6.0

FLUTES      = 20          # straight knurl flutes
FLUTE_R     = 1.2
FLUTE_DEPTH = 0.7
FLUTE_CR    = HEAD_R + FLUTE_R - FLUTE_DEPTH

TIP_CHAM   = 0.8          # 45 deg lead-in at the thread tip
TOTAL_H    = HEAD_H + THREAD_LEN      # 30 mm overall

half_crest = (R_APEX - R_CREST) * FLANK
half_root  = (R_APEX - R_ROOT) * FLANK

# ---------------- 1. knurled head ----------------
head = cq.Workplane("XY").circle(HEAD_R).extrude(HEAD_H)

# straight knurl: vertical flutes cut around the head OD
pts = [(FLUTE_CR * cos(2*pi*i/FLUTES), FLUTE_CR * sin(2*pi*i/FLUTES)) for i in range(FLUTES)]
flute_tool = cq.Workplane("XY").pushPoints(pts).circle(FLUTE_R).extrude(HEAD_H + 2.0)
head = head.cut(flute_tool)

# screwdriver slot, open on the build-plate face, 6 mm deep
slot_tool = cq.Workplane("XY").box(2*HEAD_R + 6.0, SLOT_W, SLOT_DEPTH, centered=(True, True, False))
head = head.cut(slot_tool)

# ---------------- 2. threaded body ----------------
core = (cq.Workplane("XY").workplane(offset=HEAD_H - 1.0)
        .circle(R_CORE).extrude(THREAD_LEN + 1.0))

profile = cq.Workplane("XZ").polyline([
    (R_BURY,  -half_root),
    (R_ROOT,  -half_root),
    (R_CREST, -half_crest),
    (R_CREST,  half_crest),
    (R_ROOT,   half_root),
    (R_BURY,   half_root),
]).close()

helix  = cq.Wire.makeHelix(pitch=PITCH, height=THREAD_LEN + PITCH/2.0, radius=R_CORE)
thread = profile.sweep(helix, isFrenet=True).translate((0, 0, HEAD_H - PITCH/2.0))

# ---------------- 3. assemble ----------------
body = head.union(core).union(thread)

# flat top at the thread tip
body = body.cut(cq.Workplane("XY").box(60, 60, 20, centered=(True, True, False))
                .translate((0, 0, TOTAL_H)))

# 45 deg lead-in chamfer at the tip
ring = (cq.Workplane("XY").workplane(offset=TOTAL_H - TIP_CHAM)
        .circle(25.0).extrude(R_CORE + 2.0))
cone = cq.Solid.makeCone(R_CORE, 0.0, R_CORE,
                         cq.Vector(0, 0, TOTAL_H - TIP_CHAM), cq.Vector(0, 0, 1))
body = body.cut(ring.cut(cq.Workplane(obj=cone)))

result = body
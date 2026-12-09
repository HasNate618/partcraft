import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PITCH        = 1.814     # 14 TPI - common on cooler drain spouts
THREAD_LEN   = 18.0      # threaded engagement length
BORE_D       = 19.5      # minor dia of internal thread (bore)
THREAD_DEPTH = 1.05      # -> internal major dia 21.6
CAP_OD       = 32.0
CAP_H        = 25.0
POCKET_D     = 26.0      # washer pocket (std garden-hose washer 25.4 OD x 3.2 thk)
POCKET_DEPTH = 3.2
FLUTE_N      = 24
FLUTE_D      = 3.0
TAB_R        = 19.0
TAB_D        = 9.0
TAB_HOLE_D   = 3.2
TAB_Z        = 9.0
TAB_H        = 8.0

R_BORE = BORE_D / 2.0
R_RIB  = R_BORE - 0.05          # rib base, slightly inside bore (avoids coincident faces)
R_MAJ  = R_RIB + THREAD_DEPTH   # major radius
W_BASE = 0.98 * PITCH
W_TOP  = W_BASE - 2.0 * math.tan(math.radians(30.0)) * THREAD_DEPTH

# ---------------- internal thread cutter ----------------
helix = cq.Wire.makeHelix(PITCH, THREAD_LEN, R_RIB)
prof = (cq.Workplane("XZ")
        .center(R_RIB, 0)
        .moveTo(0, -W_BASE / 2)
        .lineTo(0,  W_BASE / 2)
        .lineTo(THREAD_DEPTH,  W_TOP / 2)
        .lineTo(THREAD_DEPTH, -W_TOP / 2)
        .close())
thread = prof.sweep(helix, isFrenet=True)

# ---------------- body ----------------
body = cq.Workplane("XY").circle(CAP_OD / 2).extrude(CAP_H)

# knurl flutes for grip
pts = [(CAP_OD / 2 * math.cos(2 * math.pi * i / FLUTE_N),
        CAP_OD / 2 * math.sin(2 * math.pi * i / FLUTE_N)) for i in range(FLUTE_N)]
flutes = cq.Workplane("XY").pushPoints(pts).circle(FLUTE_D / 2).extrude(CAP_H)
body = body.cut(flutes)

# tether tab (so the cap doesn't get lost)
tab = cq.Solid.makeCylinder(TAB_D / 2, TAB_H, cq.Vector(TAB_R, 0, TAB_Z), cq.Vector(0, 0, 1))
body = body.union(tab)

# ---------------- internal features ----------------
bore    = cq.Solid.makeCylinder(R_BORE, THREAD_LEN + 1.0, cq.Vector(0, 0, -1.0), cq.Vector(0, 0, 1))
pocket  = cq.Solid.makeCylinder(POCKET_D / 2, POCKET_DEPTH, cq.Vector(0, 0, THREAD_LEN), cq.Vector(0, 0, 1))
tabhole = cq.Solid.makeCylinder(TAB_HOLE_D / 2, TAB_H + 6.0, cq.Vector(TAB_R, 0, TAB_Z - 3.0), cq.Vector(0, 0, 1))
lead    = cq.Solid.makeCone(R_BORE + 1.2, R_BORE, 1.2, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))

body = body.cut(pocket).cut(bore).cut(tabhole).cut(lead).cut(thread)

# soften top edges
body = body.edges(">Z").chamfer(0.8)

result = body
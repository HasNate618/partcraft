import cadquery as cq
import math

PITCH        = 1.814
THREAD_LEN   = 18.0
BORE_D       = 19.5
THREAD_DEPTH = 1.05
CAP_OD       = 32.0
CAP_H        = 25.0
POCKET_D     = 26.0
POCKET_DEPTH = 3.2
FLUTE_N      = 24
FLUTE_D      = 3.0
TAB_R        = 19.0
TAB_D        = 9.0
TAB_HOLE_D   = 3.2
TAB_Z        = 9.0
TAB_H        = 8.0

R_BORE = BORE_D / 2.0
R_RIB  = R_BORE - 0.05
W_BASE = 0.98 * PITCH
W_TOP  = W_BASE - 2.0 * math.tan(math.radians(30.0)) * THREAD_DEPTH

body = cq.Workplane("XY").circle(CAP_OD / 2).extrude(CAP_H)

pts = [(CAP_OD / 2 * math.cos(2 * math.pi * i / FLUTE_N),
        CAP_OD / 2 * math.sin(2 * math.pi * i / FLUTE_N)) for i in range(FLUTE_N)]
flutes = cq.Workplane("XY").pushPoints(pts).circle(FLUTE_D / 2).extrude(CAP_H)
body = body.cut(flutes)

tab = cq.Solid.makeCylinder(TAB_D / 2, TAB_H, cq.Vector(TAB_R, 0, TAB_Z), cq.Vector(0, 0, 1))
body = body.union(tab)

bore    = cq.Solid.makeCylinder(R_BORE, THREAD_LEN + 1.0, cq.Vector(0, 0, -1.0), cq.Vector(0, 0, 1))
pocket  = cq.Solid.makeCylinder(POCKET_D / 2, POCKET_DEPTH, cq.Vector(0, 0, THREAD_LEN), cq.Vector(0, 0, 1))
tabhole = cq.Solid.makeCylinder(TAB_HOLE_D / 2, TAB_H + 6.0, cq.Vector(TAB_R, 0, TAB_Z - 3.0), cq.Vector(0, 0, 1))
lead    = cq.Solid.makeCone(R_BORE + 1.2, R_BORE, 1.2, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))

body = body.cut(pocket).cut(bore).cut(tabhole).cut(lead)

result = body
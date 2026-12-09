import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
R_PEAK    = 34.0    # radius at the six grip lobes  (overall dia 68)
R_VALLEY  = 25.0    # radius at the flutes between them
LOBE_N    = 6
HEIGHT    = 30.0    # knob height - chunky enough for gloves
TOP_FILLET = 3.0
BOT_FILLET = 1.5
THRU_D    = 6.6     # M6 clearance hole
NUT_AF    = 10.0    # M6 hex nut across flats
NUT_DEPTH = 7.0     # captive nut pocket depth

# ---------------- smooth scalloped grip profile ----------------
pts = []
for i in range(LOBE_N):
    ap = math.radians(360.0 / LOBE_N * i)
    av = math.radians(360.0 / LOBE_N * i + 180.0 / LOBE_N)
    pts.append((R_PEAK * math.cos(ap), R_PEAK * math.sin(ap)))
    pts.append((R_VALLEY * math.cos(av), R_VALLEY * math.sin(av)))

knob = cq.Workplane("XY").spline(pts, periodic=True, makeWire=True).extrude(HEIGHT)

# comfortable rounded rim top and bottom
knob = knob.faces(">Z").edges().fillet(TOP_FILLET)
knob = knob.faces("<Z").edges().fillet(BOT_FILLET)

# ---------------- mounting: M6 through hole ----------------
knob = knob.faces(">Z").workplane().hole(THRU_D)

# ---------------- captive hex nut pocket in the underside ----------------
r_hex = NUT_AF / math.sqrt(3.0)
pocket = cq.Workplane("XY").polygon(6, 2.0 * r_hex).extrude(NUT_DEPTH)
knob = knob.cut(pocket)

result = knob
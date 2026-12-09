import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
R_BODY     = 31.0     # body radius            -> dia 62
HEIGHT     = 30.0     # knob height
TOP_R      = 11.0     # top roundover radius   -> big comfy dome edge
BOT_CHAM   = 1.5      # chamfer on the base edge
FLUTE_N    = 6        # number of grip flutes
FLUTE_R    = 8.0      # flute cutter radius
FLUTE_DIST = 32.0     # cutter centre distance -> ~7 mm deep flutes
FLUTE_PHASE = 30.0    # clocking of the flute pattern
THRU_D     = 6.8      # M6 clearance hole (opened up for FDM shrinkage)
NUT_AF     = 10.3     # M6 hex nut across flats, allowance for print shrink
NUT_DEPTH  = 6.5      # captive nut pocket depth

# ---------------- body ----------------
knob = cq.Workplane("XY").circle(R_BODY).extrude(HEIGHT)

# domed top and broken base edge
knob = knob.faces(">Z").edges().fillet(TOP_R)
knob = knob.faces("<Z").edges().chamfer(BOT_CHAM)

# ---------------- grip flutes ----------------
for i in range(FLUTE_N):
    a = math.radians(360.0 / FLUTE_N * i)
    knob = knob.cut(
        cq.Workplane("XY")
        .center(FLUTE_DIST * math.cos(a), FLUTE_DIST * math.sin(a))
        .circle(FLUTE_R)
        .extrude(HEIGHT)
    )

# ---------------- mounting: M6 through hole ----------------
knob = knob.faces(">Z").workplane().hole(THRU_D)

# ---------------- captive hex nut pocket in the underside ----------------
r_hex = NUT_AF / math.sqrt(3.0)
pocket = cq.Workplane("XY").polygon(6, 2.0 * r_hex).extrude(NUT_DEPTH)
knob = knob.cut(pocket)

result = knob
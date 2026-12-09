import cadquery as cq
import math

# ---------- parameters (mm) ----------
KNOB_D     = 55.0     # knob outer diameter
KNOB_H     = 30.0     # overall height
TOP_FILLET = 2.5      # comfort radius on top rim
BOT_CHAM   = 1.0      # base chamfer (print friendly)

BORE_D     = 12.2     # shaft bore (12 mm shaft)
TOP_WEB    = 4.0      # material left above the blind bore
BORE_CHAM  = 1.5      # lead-in chamfer at bore mouth

SCREW_D    = 5.0      # set-screw cross holes
SCREW_Z    = 15.0     # height of cross holes above base

N_FLUTES   = 36       # straight knurl flutes
FLUTE_R    = 1.5      # flute cutter radius
FLUTE_DEP  = 2.0      # knurl depth

# ---------- 1. body ----------
body = cq.Workplane("XY").circle(KNOB_D / 2).extrude(KNOB_H)
body = body.faces(">Z").edges().fillet(TOP_FILLET)
body = body.faces("<Z").edges().chamfer(BOT_CHAM)

# ---------- 2. deep straight knurl: axial flutes around the rim ----------
r_cut = KNOB_D / 2 + FLUTE_R - FLUTE_DEP
pts = [(r_cut * math.cos(2 * math.pi * i / N_FLUTES),
        r_cut * math.sin(2 * math.pi * i / N_FLUTES)) for i in range(N_FLUTES)]
flutes = (cq.Workplane("XY").pushPoints(pts).circle(FLUTE_R)
          .extrude(KNOB_H + 4).translate((0, 0, -2)))
body = body.cut(flutes)

# ---------- 3. blind shaft bore (4 mm top web) ----------
bore = (cq.Workplane("XY").workplane(offset=-1)
        .circle(BORE_D / 2).extrude(KNOB_H - TOP_WEB + 1))
body = body.cut(bore)

lead = (cq.Workplane("XY").workplane(offset=-1).circle(BORE_D / 2 + BORE_CHAM)
        .workplane(offset=BORE_CHAM + 1).circle(BORE_D / 2).loft(ruled=True))
body = body.cut(lead)

# ---------- 4. two 5 mm cross holes, 90 deg apart, 15 mm from base ----------
cross = (cq.Workplane("XY").circle(SCREW_D / 2).extrude(70)
         .translate((0, 0, -35)).rotate((0, 0, 0), (0, 1, 0), 90)
         .translate((0, 0, SCREW_Z)))
body = body.cut(cross).cut(cross.rotate((0, 0, 0), (0, 0, 1), 90))

result = body
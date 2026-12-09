import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
BODY_D      = 50.0    # central hub diameter
HEIGHT      = 30.0    # knob height (chunky for gloved hands)
LOBE_N      = 6       # number of grip lobes
LOBE_D      = 22.0    # grip lobe diameter
LOBE_R      = 24.0    # lobe centre radius  -> overall dia ~70 mm
LOBE_FILLET = 4.0     # softens the valleys between hub and lobes
TOP_FILLET  = 3.0     # rounded top rim
BOT_FILLET  = 1.5     # broken bottom edge
THRU_D      = 6.6     # M6 clearance hole
NUT_AF      = 10.0    # M6 hex nut across flats
NUT_DEPTH   = 7.0     # hex nut pocket depth

# ---------------- grip body ----------------
knob = cq.Workplane("XY").circle(BODY_D / 2.0).extrude(HEIGHT)

for i in range(LOBE_N):
    ang = math.radians(i * 360.0 / LOBE_N)
    knob = knob.union(
        cq.Workplane("XY")
        .center(LOBE_R * math.cos(ang), LOBE_R * math.sin(ang))
        .circle(LOBE_D / 2.0)
        .extrude(HEIGHT)
    )

# soften the vertical valleys so fingers/gloves roll over them
knob = knob.edges("|Z").fillet(LOBE_FILLET)
# round the top rim
knob = knob.faces(">Z").edges().fillet(TOP_FILLET)
# break the bottom edge
knob = knob.faces("<Z").edges().fillet(BOT_FILLET)

# ---------------- mounting: M6 through hole ----------------
knob = knob.faces(">Z").workplane().hole(THRU_D)

# ---------------- captive hex nut pocket in the underside ----------------
r_hex = NUT_AF / math.sqrt(3.0)          # circumradius of the hexagon
pocket = cq.Workplane("XY").polygon(6, 2.0 * r_hex).extrude(NUT_DEPTH)
knob = knob.cut(pocket)

result = knob
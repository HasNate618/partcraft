import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
WHEEL_D   = 34.0     # overall grip diameter (chunky)
WHEEL_T   = 14.0     # axial thickness
FLUTES    = 10       # finger scallops around the rim
FLUTE_R   = 4.5      # scallop cutter radius
FLUTE_CUT = 2.2      # radial scallop depth
CHAM_TOP  = 1.2      # top rim chamfer
CHAM_BOT  = 0.8      # bottom rim chamfer

SHAFT_D   = 5.2      # through hole = M5 clearance
NUT_AF    = 8.25     # hex nut pocket across flats (M5 nut = 8.0)
NUT_DEPTH = 4.5      # nut pocket depth (M5 nut = 4.0 thick)
LEAD_AF   = 9.4      # lead-in chamfer at the pocket mouth
LEAD_H    = 0.8


def hex_prism(af, z0, z1):
    """Hexagonal prism with across-flats = af, spanning z0..z1."""
    R = af / (2.0 * math.cos(math.radians(30)))
    pts = [(R * math.cos(math.radians(60 * i)),
            R * math.sin(math.radians(60 * i))) for i in range(6)]
    return (cq.Workplane("XY").polyline(pts).close()
            .extrude(z1 - z0).translate((0, 0, z0)))


# 1) blank disc, rim edges broken
wheel = cq.Workplane("XY").circle(WHEEL_D / 2).extrude(WHEEL_T)
wheel = wheel.faces(">Z").chamfer(CHAM_TOP).faces("<Z").chamfer(CHAM_BOT)

# 2) finger scallops around the rim
flute_pos = WHEEL_D / 2 + FLUTE_R - FLUTE_CUT
cutter = (cq.Workplane("XY").circle(FLUTE_R)
          .extrude(WHEEL_T + 6).translate((0, 0, -3)))
scallops = None
for i in range(FLUTES):
    c = cutter.translate((flute_pos, 0, 0)).rotate((0, 0, 0), (0, 0, 1),
                                                   i * 360.0 / FLUTES)
    scallops = c if scallops is None else scallops.union(c)
wheel = wheel.cut(scallops)

# 3) hex nut trap in the underside + M5 through hole
nut_pocket = hex_prism(NUT_AF, -0.5, NUT_DEPTH)
lead_in    = hex_prism(LEAD_AF, -0.5, LEAD_H)
shaft_hole = (cq.Workplane("XY").circle(SHAFT_D / 2)
              .extrude(WHEEL_T + 2).translate((0, 0, -1)))
# countersunk lead-in on the top face so the screw starts easily
top_csk = (cq.Workplane("XY").add(
    cq.Solid.makeCone(SHAFT_D / 2 + 0.9, SHAFT_D / 2, 0.9,
                      cq.Vector(0, 0, WHEEL_T - 0.9), cq.Vector(0, 0, 1))))
wheel = wheel.cut(nut_pocket.union(lead_in).union(shaft_hole).union(top_csk))

result = wheel
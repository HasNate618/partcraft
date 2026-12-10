import cadquery as cq
from math import tan, radians, cos

T25 = tan(radians(25.0))
C25 = cos(radians(25.0))

# ---- parameters (mm)
BASE_W, BASE_D, BASE_T = 300.0, 260.0, 10.0   # base plate
WALL, PAD_T = 6.0, 15.0                       # 6 mm walls, 15 mm pads
CR_IN = 40.0                                  # body contact radius of the U-cradle
CR_PAD_OUT = CR_IN + PAD_T                    # 55
CR_SHELL_OUT = CR_PAD_OUT + WALL              # 61
FRONT_H = 180.0                               # front cradle height
CR_CZ = FRONT_H - CR_SHELL_OUT                # 119 cradle axis height
CY0, CY1 = 20.0, 80.0                         # cradle depth range
LEG_X, LEG_TOP = 48.0, 88.0                   # leg plate position / top
ARM_TOP = 120.0                               # rear arm height
ARM_ANG = 25.0                                # rear arm lean from vertical

# ---- base plate with rounded corners and 4 foot recesses
base = (cq.Workplane("XY")
        .box(BASE_W, BASE_D, BASE_T, centered=(True, True, True))
        .translate((0.0, BASE_D / 2.0, BASE_T / 2.0))
        .edges("|Z").fillet(20.0))
feet = (cq.Workplane("XY")
        .pushPoints([(120, 30), (-120, 30), (120, 230), (-120, 230)])
        .circle(10.0).extrude(5.0))           # 20 mm dia x 5 deep recesses
base = base.cut(feet)

# ---- two front leg plates (6 mm walls)
legs = (cq.Workplane("XY")
        .pushPoints([(LEG_X, (CY0 + CY1) / 2.0), (-LEG_X, (CY0 + CY1) / 2.0)])
        .rect(WALL, CY1 - CY0)
        .extrude(LEG_TOP - BASE_T)
        .translate((0, 0, BASE_T)))


def half_pipe(r_in, r_out, y0, y1, cz):
    """lower half of an annular tube, axis along +Y, centred at (0, *, cz)"""
    L = y1 - y0
    ring = cq.Workplane("XY").circle(r_out).circle(r_in).extrude(L)
    ring = ring.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, y1, cz))
    cutter = cq.Workplane("XY").box(600, 600, 300).translate((0, 0, cz + 150))
    return ring.cut(cutter)


shell = half_pipe(CR_PAD_OUT, CR_SHELL_OUT, CY0, CY1, CR_CZ)      # 6 mm cradle wall
pad = half_pipe(CR_IN, CR_PAD_OUT, CY0 + 4, CY1 - 4, CR_CZ)       # 15 mm cradle pad

# ---- rear support arm, leaning back 25 deg, 6 mm plate + 15 mm pad
yf0 = 83.2                                    # pad face at base top level
def yf(z):
    return yf0 + (z - BASE_T) * T25

off_pad = PAD_T / C25                         # horizontal offset of 15 mm pad
off_pl = off_pad + WALL / C25                 # + 6 mm plate
Z_PAD_TOP = ARM_TOP - 4.0

arm = (cq.Workplane("YZ")
       .polyline([(yf(BASE_T) + off_pad, BASE_T), (yf(ARM_TOP) + off_pad, ARM_TOP),
                  (yf(ARM_TOP) + off_pl, ARM_TOP), (yf(BASE_T) + off_pl, BASE_T)])
       .close().extrude(50.0, both=True))
armpad = (cq.Workplane("YZ")
          .polyline([(yf(BASE_T), BASE_T), (yf(Z_PAD_TOP), Z_PAD_TOP),
                     (yf(Z_PAD_TOP) + off_pad, Z_PAD_TOP), (yf(BASE_T) + off_pad, BASE_T)])
          .close().extrude(45.0, both=True))

result = (base.union(legs).union(shell).union(pad).union(arm).union(armpad)).clean()
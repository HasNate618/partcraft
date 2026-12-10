import cadquery as cq

# ---- parameters (mm) ----
R_OUT = 60.0          # 120 mm diameter
H = 18.0              # overall height
T_WALL = 2.0          # wall thickness at the base of the cavity
T_FLOOR = 3.0         # floor thickness
RIM_BAND = 6.0        # width of the flat top rim band
RIM_FILLET = 1.5      # rounded top edge of the rim
R_IN_BOT = R_OUT - T_WALL      # 58
R_IN_TOP = R_OUT - RIM_BAND    # 54
TAPER_Z = 10.0        # inner wall starts widening toward the rim here
BASE_FILLET = 1.0

WELL_R = 10.0         # 20 mm diameter coin well
WELL_DEPTH = 2.4      # leaves 0.6 mm of material under a 3 mm floor
WELL_OFF = 25.0       # off-centre

r1 = BASE_FILLET
r2 = RIM_FILLET
c1 = 45.0 ** 0.5 / 2.0 * (2 ** 0.5)  # cos45 of unit -> use explicit values below
import math
cos45 = math.cos(math.radians(45.0))

# ---- closed cross-section profile in the XZ plane (x = radius, y = height) ----
prof = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(R_OUT - r1, 0.0)                       # flat base
    .threePointArc(                                # 1 mm bottom edge round
        (R_OUT - r1 + r1 * cos45, r1 - r1 * cos45),
        (R_OUT, r1),
    )
    .lineTo(R_OUT, H - r2)                         # outer wall
    .threePointArc(                                # 1.5 mm rounded rim edge
        (R_OUT - r2 + r2 * cos45, H - r2 + r2 * cos45),
        (R_OUT - r2, H),
    )
    .lineTo(R_IN_TOP, H)                           # 6 mm wide flat rim band
    .lineTo(R_IN_BOT, TAPER_Z)                     # inner wall opening up to the rim
    .lineTo(R_IN_BOT, T_FLOOR)                     # inner wall (2 mm)
    .lineTo(0.0, T_FLOOR)                          # floor
    .lineTo(0.0, 0.0)
    .close()
)

body = prof.revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))

# ---- recessed coin well, off-centre ----
well = (
    cq.Workplane("XY")
    .workplane(offset=T_FLOOR - WELL_DEPTH)
    .center(WELL_OFF, 0.0)
    .circle(WELL_R)
    .extrude(WELL_DEPTH + 1.0)
)

result = body.cut(well)

# small break on the well's top edge for a clean rim look
result = result.faces(">Z").faces().edges()  # no-op handle, kept simple
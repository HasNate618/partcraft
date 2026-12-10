import cadquery as cq

# ---------------- Dimensions (mm) ----------------
H         = 25.0     # overall height
FLOOR     = 3.0      # floor thickness
R_TOP_O   = 100.0    # outer radius at the rim  -> 200 mm overall diameter
R_RIM_I   = 85.0     # inner radius at the rim  -> 15 mm wide flat rim
R_FLOOR_I = 90.0     # cavity radius at floor level (gentle inward taper going up)
R_TOP_W   = 92.50    # outer radius at z = FLOOR (=> 2.5 mm wall at the bottom)
SLOPE     = (R_TOP_O - R_TOP_W) / (H - FLOOR)   # outer wall slope (r per z)

R_BOT     = R_TOP_W - SLOPE * FLOOR             # outer radius at z = 0
CHAM      = 1.0                                 # bottom edge break
R_CH      = R_BOT - CHAM                        # flat bottom radius (sits flat)
R_CH_UP   = R_BOT + SLOPE * CHAM                # outer radius at top of chamfer

# ---------------- Cove (floor-to-wall fillet) built into the profile ----------------
RCOVE = 3.0
u2    = (-(R_FLOOR_I - R_RIM_I), H - FLOOR)                    # wall direction (up/inward)
L     = (u2[0]**2 + u2[1]**2) ** 0.5
u2    = (u2[0] / L, u2[1] / L)                                 # unit wall direction
import math
theta = math.acos(min(1.0, max(-1.0, abs(u2[0]))))              # cavity wedge half-angles
half  = theta / 2.0
t     = RCOVE / math.tan(half)                                  # tangent distance from corner
tan_wall = (R_FLOOR_I + u2[0] * t, FLOOR + u2[1] * t)           # tangent pt on wall
cx, cz   = R_FLOOR_I - t, FLOOR + RCOVE                         # arc centre
a1  = math.atan2(tan_wall[1] - cz, tan_wall[0] - cx)
a2  = math.atan2(FLOOR - cz, R_FLOOR_I - t - cx)
am  = (a1 + a2) / 2.0
mid = (cx + RCOVE * math.cos(am), cz + RCOVE * math.sin(am))    # arc midpoint

# ---------------- Revolved cross section ----------------
profile = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)                 # bottom centre
    .lineTo(R_CH, 0.0)                # flat bottom
    .lineTo(R_CH_UP, CHAM)            # bottom edge break
    .lineTo(R_TOP_O, H)               # gently sloped outer wall
    .lineTo(R_RIM_I, H)               # 15 mm wide flat rim
    .lineTo(tan_wall[0], tan_wall[1]) # inner wall, gentle taper
    .threePointArc(mid, (R_FLOOR_I - t, FLOOR))   # cove into the floor
    .lineTo(0.0, FLOOR)               # cavity floor
    .close()
)

# axis points are in the workplane's local frame: local +Y of the XZ plane == world +Z
result = profile.revolve(360, (0, 0, 0), (0, 1, 0))
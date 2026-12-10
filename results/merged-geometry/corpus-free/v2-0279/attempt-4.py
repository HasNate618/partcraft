import cadquery as cq
import math

# ---------------- Dimensions (mm) ----------------
H          = 25.0     # overall height
FLOOR      = 3.0      # floor thickness
R_TOP_O    = 100.0    # outer radius at the rim  -> 200 mm overall diameter
R_RIM_I    = 85.0     # inner radius at the rim  -> 15 mm wide flat rim
R_CAV_BOT  = 82.5     # cavity radius at floor level (cavity opens gently upward)
WALL       = 2.5      # wall thickness at the base
CHAM       = 1.0      # bottom edge break
RCOVE      = 3.0      # floor-to-wall cove radius

# inner wall direction (up / outward)
ux, uz = R_RIM_I - R_CAV_BOT, H - FLOOR
Lin = math.hypot(ux, uz)
ux, uz = ux / Lin, uz / Lin
ang_in = math.atan2(ux, uz)                       # inner wall angle from vertical

# outer wall starts 2.5 mm (perpendicular) outside the inner wall at floor level,
# and must reach R_TOP_O at the rim
R_O_FLOOR = R_CAV_BOT + WALL / math.cos(ang_in)
SLOPE     = (R_TOP_O - R_O_FLOOR) / (H - FLOOR)   # outer slope (r per z)
R_O_BOT   = R_O_FLOOR - SLOPE * FLOOR
R_CH      = R_O_BOT - CHAM                        # flat bottom (sits flat)
R_CH_UP   = R_O_BOT + SLOPE * CHAM                # top of bottom chamfer

# ---------------- Cove fillet, built into the profile ----------------
theta = math.acos(max(-1.0, min(1.0, -ux)))       # cavity wedge angle at the corner
t     = RCOVE / math.tan(theta / 2.0)             # tangent distance from the corner
tw    = (R_CAV_BOT + ux * t, FLOOR + uz * t)      # tangent point on the wall
tf    = (R_CAV_BOT - t, FLOOR)                    # tangent point on the floor
cx, cz = tf[0], FLOOR + RCOVE                     # arc centre
a0 = math.atan2(tw[1] - cz, tw[0] - cx)
a1 = math.atan2(tf[1] - cz, tf[0] - cx)
if a1 - a0 > math.pi:
    a1 -= 2 * math.pi
if a0 - a1 > math.pi:
    a1 += 2 * math.pi
am = (a0 + a1) / 2.0
mid = (cx + RCOVE * math.cos(am), cz + RCOVE * math.sin(am))

# ---------------- Revolved cross section (r, z) ----------------
profile = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)                        # bottom centre
    .lineTo(R_CH, 0.0)                       # flat bottom face
    .lineTo(R_CH_UP, CHAM)                   # bottom edge break
    .lineTo(R_TOP_O, H)                      # gently sloped outer wall
    .lineTo(R_RIM_I, H)                      # 15 mm wide flat rim
    .lineTo(tw[0], tw[1])                    # inner wall, opening gently upward
    .threePointArc(mid, tf)                  # cove into the floor
    .lineTo(0.0, FLOOR)                      # cavity floor
    .close()
)

# axis points are in the workplane's local frame (local +Y == world +Z for the XZ plane)
result = profile.revolve(360, (0, 0, 0), (0, 1, 0))
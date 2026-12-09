import cadquery as cq
import math

# ---------------- Parameters (mm) ----------------
# Integrated drip saucer
S_OD, S_FLOOR, S_H, S_WALL = 96.0, 3.0, 16.0, 3.5
S_ID = S_OD - 2 * S_WALL

# Pot
P_Z0, P_TOP = 9.0, 62.0          # pot underside / start of rim collar
R_BOT, R_TOP = 33.0, 40.85       # outer radii of tapered body
RIM_H, R_RIM = 4.0, 42.0         # rim collar
TOTAL_H = P_TOP + RIM_H          # 66

FLOOR_T = 5.0                    # floor thickness
CAV_Z0 = P_Z0 + FLOOR_T
SLOPE = (R_TOP - R_BOT) / (P_TOP - P_Z0)
R_IN_TOP = 37.5                  # cavity radius at rim top
R_IN_BOT = R_IN_TOP - SLOPE * (TOTAL_H - CAV_Z0)

FOOT_R, FOOT_RING, FOOT_Z = 5.0, 26.0, 2.0

# ---------------- Drip saucer ----------------
saucer = cq.Workplane("XY").circle(S_OD / 2).extrude(S_H)
saucer = saucer.cut(
    cq.Workplane("XY").workplane(offset=S_FLOOR).circle(S_ID / 2).extrude(S_H)
)

# ---------------- Pot body (slight outward taper) ----------------
body = (
    cq.Workplane("XY")
    .workplane(offset=P_Z0).circle(R_BOT)
    .workplane(offset=P_TOP - P_Z0).circle(R_TOP)
    .loft()
)
body = body.union(
    cq.Workplane("XY").workplane(offset=P_TOP).circle(R_RIM).extrude(RIM_H)
)

# ---------------- Soil cavity ----------------
cav = (
    cq.Workplane("XY")
    .workplane(offset=CAV_Z0).circle(R_IN_BOT)
    .workplane(offset=TOTAL_H + 1.0 - CAV_Z0).circle(R_IN_TOP + SLOPE)
    .loft()
)
body = body.cut(cav)

# ---------------- Drainage holes ----------------
drain = (
    cq.Workplane("XY").workplane(offset=P_Z0 - 1.0).circle(4.0).extrude(FLOOR_T + 2.0)
)
ring_pts = [
    (18.0 * math.cos(math.radians(a)), 18.0 * math.sin(math.radians(a)))
    for a in (45, 135, 225, 315)
]
drain = drain.union(
    cq.Workplane("XY").workplane(offset=P_Z0 - 1.0)
    .pushPoints(ring_pts).circle(2.5).extrude(FLOOR_T + 2.0)
)
body = body.cut(drain)

# ---------------- Feet (lift pot off the saucer floor) ----------------
foot_pts = [
    (FOOT_RING * math.cos(math.radians(a)), FOOT_RING * math.sin(math.radians(a)))
    for a in (0, 90, 180, 270)
]
feet = (
    cq.Workplane("XY").workplane(offset=FOOT_Z)
    .pushPoints(foot_pts).circle(FOOT_R).extrude(P_Z0 - FOOT_Z + 0.5)
)

# ---------------- Assemble ----------------
result = body.union(feet).union(saucer)

# Soften the rim
result = result.faces(">Z").edges().fillet(0.8)
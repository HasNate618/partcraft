import cadquery as cq
import math

# ---------------- finished-part dimensions (mm) ----------------
TIP_TARGET  = 22.5                 # 45 mm tip-to-tip
ROOT_TARGET = 12.5                 # 10 mm deep lobes (22.5 - 10)
POINTS      = 6
TOTAL_H     = 20.0                 # overall height
BOSS_H      = 14.0                 # threaded hub height
PLATE_T     = TOTAL_H - BOSS_H     # 6 mm star grip plate
BOSS_D      = 16.0                 # hub dia -> (16 - 6.6)/2 = 4.7 mm wall
TAP_D       = 6.6                  # 5/16-18 UNC tap drill (~0.257 in)
FILLET      = 1.0

half = math.radians(180.0 / POINTS)   # 30 deg

def tip_half_angle(R, r):
    """half of the included angle at a star point"""
    return math.atan2(r * math.sin(half), R - r * math.cos(half))

def valley_half_angle(R, r):
    """angle between a star edge and the outward radial line at a valley"""
    dx, dy = R - r * math.cos(half), r * math.sin(half)
    return math.acos((R * math.cos(half) - r) / math.hypot(dx, dy))

# The 1 mm edge rounds pull the sharp points back and fill the valleys in,
# so solve for profile radii whose filleted envelope hits the targets.
R, r = TIP_TARGET, ROOT_TARGET
for _ in range(40):
    f = FILLET / math.sin(tip_half_angle(R, r)) - FILLET     # point cut-back
    g = FILLET / math.sin(valley_half_angle(R, r)) - FILLET  # valley fill-in
    R, r = TIP_TARGET + f, ROOT_TARGET - g

# ---------------- geometry ----------------
pts = []
for i in range(2 * POINTS):
    a = math.radians(i * 180.0 / POINTS)
    rad = R if i % 2 == 0 else r
    pts.append((rad * math.cos(a), rad * math.sin(a)))

# star grip plate lies flat on the bed, hub boss rises from it: no overhangs
plate = cq.Workplane("XY").polyline(pts).close().extrude(PLATE_T)
boss = (
    cq.Workplane("XY")
    .circle(BOSS_D / 2.0)
    .extrude(BOSS_H)
    .translate((0, 0, PLATE_T))
)

knob = plate.union(boss)

# 5/16-18 threaded hole: modelled at tap-drill size so it can be tapped
knob = knob.faces(">Z").workplane().hole(TAP_D)

# 1 mm fillets on all edges
knob = knob.edges().fillet(FILLET)

result = knob
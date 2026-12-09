import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
TIP_R   = 22.5      # 45 mm tip-to-tip
ROOT_R  = 12.5      # lobes 10 mm deep (22.5 - 10)
POINTS  = 6
TOTAL_H = 20.0      # overall height
BOSS_H  = 14.0      # hub height
PLATE_T = TOTAL_H - BOSS_H   # 6 mm star grip plate
BOSS_D  = 16.0      # hub diameter -> (16-6.6)/2 = 4.7 mm wall
TAP_D   = 6.6       # 5/16-18 UNC tap drill (~0.257")
FILLET  = 1.0

# ---------------- star profile ----------------
pts = []
for i in range(2 * POINTS):
    a = math.radians(i * 180.0 / POINTS)
    r = TIP_R if i % 2 == 0 else ROOT_R
    pts.append((r * math.cos(a), r * math.sin(a)))

# star grip plate (top of the part), hub below so it prints flat
plate = (
    cq.Workplane("XY")
    .polyline(pts)
    .close()
    .extrude(PLATE_T)
    .translate((0, 0, BOSS_H))
)
boss = cq.Workplane("XY").circle(BOSS_D / 2.0).extrude(BOSS_H)

knob = plate.union(boss)

# threaded hole for the bolt (tap-drill size, so it self-taps / can be tapped)
knob = knob.faces(">Z").workplane().hole(TAP_D)

# 1 mm fillets on every edge
knob = knob.edges().fillet(FILLET)

result = knob
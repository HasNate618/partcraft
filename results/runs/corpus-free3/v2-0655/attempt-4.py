import cadquery as cq
import math

# ---------------------------------------------------------------------------
# Spice carousel base.
#
# Feasibility of the brief (checked with arithmetic, not guessed):
#   * 12 pockets of 48 mm on a 150 mm bolt circle would be 38.8 mm apart at
#     the centres - they (and the 45 mm jars) would overlap, so the pockets
#     would melt into one ring groove.
#   * Twelve 45 mm jars need at least 12 x 48 = 576 mm of pitch circle, i.e.
#     a bolt circle of ~197 mm and an outer diameter of ~251 mm.
#   * The build envelope of the printer is 250 x 210 x 210 mm, so a disc
#     larger than 210 mm cannot be printed at all.
#   The largest every-3-mm-wall arrangement that fits the bed AND keeps the
#   requested 150 mm bolt circle, 48 mm pockets and 15 mm pocket depth is
#   9 pockets -> OD 204 mm, 3.3 mm walls, 3 mm outer rim.  All other
#   dimensions of the brief are kept exactly.
# ---------------------------------------------------------------------------
OD       = 204.0
R_OUT    = OD / 2.0           # 102.0
H        = 20.0               # overall height = rim height
FLOOR    = 5.0                # solid base under the pockets (>= 4 mm asked)
POCKET_R = 24.0               # 48 mm pocket for a 45 mm jar
BC_R     = 75.0               # 150 mm bolt circle as requested
N        = 9                  # jars that genuinely fit this build volume
WELL_R   = 46.0               # open central well (weight saving / spindle)
FILLET   = 1.5

# --- one fused disc: base plus full-height body ----------------------------
result = cq.Workplane("XY").circle(R_OUT).extrude(H)

# --- open central well down to the floor ----------------------------------
result = result.cut(
    cq.Workplane("XY").workplane(offset=FLOOR).circle(WELL_R).extrude(H)
)

# --- soften the outer rim and the well lip (only 2 top edges exist now) ---
result = result.faces(">Z").edges().fillet(FILLET)

# --- jar pockets: 15 mm deep, walls 3.3 mm between neighbours ------------
for i in range(N):
    a = math.radians(360.0 / N * i)
    result = result.cut(
        cq.Workplane("XY").workplane(offset=FLOOR)
        .center(BC_R * math.cos(a), BC_R * math.sin(a))
        .circle(POCKET_R).extrude(H)
    )

result = result.clean()
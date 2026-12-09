import cadquery as cq
from math import sqrt

# ---------------- design parameters (mm) ----------------
R_OUT = 30.0            # flange outside radius -> OD 60
WIDTH = 22.0            # overall width
HALF_W = WIDTH / 2.0

GROOVE_DEPTH = 7.0                      # radial depth of the V groove
R_ROOT = R_OUT - GROOVE_DEPTH           # 23 -> root circle Ø46
ROOT_FILLET = 1.5                       # radius at the bottom of the V

BORE_R = 6.0                            # Ø12 shaft / bearing bore
BORE_CHAMFER = 0.5

R_POCKET = 14.0                         # Ø28 x 7 deep bearing seats
POCKET_FLOOR = HALF_W - 7.0             # 4.0 -> 8 mm web
POCKET_CHAMFER = 1.0

OD_CHAMFER = 1.0
EXTRA = 3.0

# Profiles are drawn on the XY plane as (axial, radial) pairs, revolved about
# the X axis (unambiguous local==world frame), then the finished wheel is
# rotated so its axis lies on Z.
def profile(ops):
    wp = cq.Workplane("XY").moveTo(*ops[0])
    for op in ops[1:]:
        if op[0] == "l":
            wp = wp.lineTo(*op[1])
        else:
            wp = wp.threePointArc(op[1], op[2])
    return wp.close()

def revolved(ops):
    return profile(ops).revolve(360.0, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0))

# ---- 1. disc with chamfered rim
disc = revolved([
    (-HALF_W, 0.0),
    ("l", (-HALF_W, R_OUT - OD_CHAMFER)),
    ("l", (-HALF_W + OD_CHAMFER, R_OUT)),
    ("l", (HALF_W - OD_CHAMFER, R_OUT)),
    ("l", (HALF_W, R_OUT - OD_CHAMFER)),
    ("l", (HALF_W, 0.0)),
])

# ---- 2. V groove cutter, rounded root
rc = R_ROOT + ROOT_FILLET * sqrt(2.0)   # root arc centre radius
tp = R_ROOT + ROOT_FILLET / sqrt(2.0)   # tangent point radius
tz = ROOT_FILLET / sqrt(2.0)            # tangent point height
R_TIP = R_OUT + 6.0
Z_TIP = R_TIP - R_ROOT                  # 13 -> flanks reach OD at z = +-7

groove = revolved([
    (Z_TIP, R_TIP),
    ("l", (tz, tp)),
    ("a", (0.0, rc - ROOT_FILLET), (-tz, tp)),
    ("l", (-Z_TIP, R_TIP)),
])

# ---- 3. bearing pockets, both faces
pocket_top = revolved([
    (POCKET_FLOOR, 0.0),
    ("l", (POCKET_FLOOR, R_POCKET)),
    ("l", (HALF_W - POCKET_CHAMFER, R_POCKET)),
    ("l", (HALF_W, R_POCKET + POCKET_CHAMFER)),
    ("l", (HALF_W + EXTRA, R_POCKET + POCKET_CHAMFER)),
    ("l", (HALF_W + EXTRA, 0.0)),
])
pocket_bot = revolved([
    (-POCKET_FLOOR, 0.0),
    ("l", (-POCKET_FLOOR, R_POCKET)),
    ("l", (-HALF_W + POCKET_CHAMFER, R_POCKET)),
    ("l", (-HALF_W, R_POCKET + POCKET_CHAMFER)),
    ("l", (-HALF_W - EXTRA, R_POCKET + POCKET_CHAMFER)),
    ("l", (-HALF_W - EXTRA, 0.0)),
])

# ---- 4. through bore with lead-in chamfers
bore = revolved([
    (-HALF_W - EXTRA, 0.0),
    ("l", (-HALF_W - EXTRA, BORE_R + BORE_CHAMFER)),
    ("l", (-HALF_W, BORE_R + BORE_CHAMFER)),
    ("l", (-HALF_W + BORE_CHAMFER, BORE_R)),
    ("l", (HALF_W - BORE_CHAMFER, BORE_R)),
    ("l", (HALF_W, BORE_R + BORE_CHAMFER)),
    ("l", (HALF_W + EXTRA, BORE_R + BORE_CHAMFER)),
    ("l", (HALF_W + EXTRA, 0.0)),
])

wheel = disc.cut(groove).cut(pocket_top).cut(pocket_bot).cut(bore)

# stand the wheel up so its axis is Z (natural print orientation: flat)
result = wheel.rotate((0, 0, 0), (0, 1, 0), -90)
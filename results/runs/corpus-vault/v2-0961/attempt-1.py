import cadquery as cq
from math import sqrt

# ---------------------------------------------------------------- parameters
R_OUT = 30.0          # flange outside radius -> OD 60 mm
WIDTH = 22.0          # overall width
HALF_W = WIDTH / 2.0  # 11 mm

GROOVE_DEPTH = 7.0                  # radial depth of the V groove
R_ROOT = R_OUT - GROOVE_DEPTH       # 23 -> root circle Ø46
ROOT_FILLET = 1.5                   # radius at the bottom of the V

BORE_R = 6.0                        # Ø12 shaft bore
BORE_CHAMFER = 0.5

R_POCKET = 14.0                     # Ø28 x 7 deep bearing seats
POCKET_FLOOR = HALF_W - 7.0         # 4.0
POCKET_CHAMFER = 1.0

OD_CHAMFER = 1.0
EXTRA = 3.0

# ---------------------------------------------------------------- helpers
def profile(ops):
    """Closed 2D profile on the XZ plane: local x = radius, local y = axis."""
    wp = cq.Workplane("XZ").moveTo(*ops[0])
    for op in ops[1:]:
        if op[0] == "l":
            wp = wp.lineTo(*op[1])
        else:
            wp = wp.threePointArc(op[1], op[2])
    return wp.close()

def revolved(ops):
    return profile(ops).revolve(360.0, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))

# ---- 1. disc with chamfered rim
disc = revolved([
    (0.0, -HALF_W),
    ("l", (R_OUT - OD_CHAMFER, -HALF_W)),
    ("l", (R_OUT, -HALF_W + OD_CHAMFER)),
    ("l", (R_OUT, HALF_W - OD_CHAMFER)),
    ("l", (R_OUT - OD_CHAMFER, HALF_W)),
    ("l", (0.0, HALF_W)),
])

# ---- 2. V groove cutter, rounded root
rc = R_ROOT + ROOT_FILLET * sqrt(2.0)   # root arc centre radius
tp = R_ROOT + ROOT_FILLET / sqrt(2.0)   # tangent point radius
tz = ROOT_FILLET / sqrt(2.0)            # tangent point height
R_TIP = R_OUT + 6.0
Z_TIP = R_TIP - R_ROOT

groove = revolved([
    (R_TIP, Z_TIP),
    ("l", (tp, tz)),
    ("a", (rc - ROOT_FILLET, 0.0), (tp, -tz)),
    ("l", (R_TIP, -Z_TIP)),
])

# ---- 3. bearing pockets both sides
pocket_top = revolved([
    (0.0, POCKET_FLOOR),
    ("l", (R_POCKET, POCKET_FLOOR)),
    ("l", (R_POCKET, HALF_W - POCKET_CHAMFER)),
    ("l", (R_POCKET + POCKET_CHAMFER, HALF_W)),
    ("l", (R_POCKET + POCKET_CHAMFER, HALF_W + EXTRA)),
    ("l", (0.0, HALF_W + EXTRA)),
])
pocket_bot = revolved([
    (0.0, -POCKET_FLOOR),
    ("l", (R_POCKET, -POCKET_FLOOR)),
    ("l", (R_POCKET, -HALF_W + POCKET_CHAMFER)),
    ("l", (R_POCKET + POCKET_CHAMFER, -HALF_W)),
    ("l", (R_POCKET + POCKET_CHAMFER, -HALF_W - EXTRA)),
    ("l", (0.0, -HALF_W - EXTRA)),
])

# ---- 4. bore with lead-in chamfers
bore = revolved([
    (0.0, -HALF_W - EXTRA),
    ("l", (BORE_R + BORE_CHAMFER, -HALF_W - EXTRA)),
    ("l", (BORE_R + BORE_CHAMFER, -HALF_W)),
    ("l", (BORE_R, -HALF_W + BORE_CHAMFER)),
    ("l", (BORE_R, HALF_W - BORE_CHAMFER)),
    ("l", (BORE_R + BORE_CHAMFER, HALF_W)),
    ("l", (BORE_R + BORE_CHAMFER, HALF_W + EXTRA)),
    ("l", (0.0, HALF_W + EXTRA)),
])

result = disc.cut(groove).cut(pocket_top).cut(pocket_bot).cut(bore)
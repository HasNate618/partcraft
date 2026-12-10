import cadquery as cq
import math

# ---- parameters (mm) ----
H          = 80.0    # overall height
R_TOP_OUT  = 45.0    # outer radius at top (90 mm OD)
WALL       = 3.0     # side wall
FLOOR      = 4.0     # base thickness
LIP_W      = 10.0    # radial width of rim lip at the top face
LIP_H      = 10.0    # height over which the wall thickens into the lip
DRAFT_DEG  = 2.0
HOLE_D     = 5.0
HOLE_R_POS = 20.0    # hole circle radius
N_HOLES    = 3

t = math.tan(math.radians(DRAFT_DEG))

def r_out(z):
    """outer radius at height z, tapering down with 2 deg draft"""
    return R_TOP_OUT - t * (H - z)

R_BOT_OUT   = r_out(0.0)          # ~42.21
Z_LIP       = H - LIP_H           # 70
R_LIP_IN    = R_TOP_OUT - LIP_W   # 35 -> 10 mm wide rim lip
R_IN_LIP_B  = r_out(Z_LIP) - WALL # cavity radius where the lip starts
R_IN_FLOOR  = r_out(FLOOR) - WALL # cavity radius at floor level

# ---- revolved profile (X = radius, local Y = height) ----
profile = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(R_BOT_OUT, 0.0)          # bottom face
    .lineTo(R_TOP_OUT, H)            # outer wall with 2 deg draft
    .lineTo(R_LIP_IN, H)             # 10 mm wide flat rim lip
    .lineTo(R_IN_LIP_B, Z_LIP)       # inner face of the lip (printable ~34 deg)
    .lineTo(R_IN_FLOOR, FLOOR)       # cavity wall with 2 deg draft
    .lineTo(0.0, FLOOR)              # floor top face
    .close()
)

result = profile.revolve(360.0, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))

# ---- three 5 mm drainage holes in the base ----
for i in range(N_HOLES):
    a = math.radians(90.0 + i * 360.0 / N_HOLES)
    x, y = HOLE_R_POS * math.cos(a), HOLE_R_POS * math.sin(a)
    drill = cq.Solid.makeCylinder(HOLE_D / 2.0, FLOOR + 4.0,
                                  cq.Vector(x, y, -2.0), cq.Vector(0, 0, 1))
    result = result.cut(cq.Workplane("XY").newObject([drill]))

result = result.clean()
import cadquery as cq
from math import cos, sin, radians

# ---- dimensions (mm) ----
H       = 65.0    # overall height
BOT     = 46.0    # outer footprint at the bottom
TOP     = 62.0    # outer width where the straight taper ends
LIP_TOP = 66.0    # outer width at the very top (flared rim)
LIP_Z   = 58.0    # height where the rim flare starts
WALL    = 2.4     # side wall thickness
FLOOR   = 2.5     # bottom thickness
NSEG    = 8       # segments per rounded corner

def rrect(w, r, n=NSEG):
    """CCW points of a rounded square of width w and corner radius r."""
    a = w / 2.0
    c = a - r
    pts = []
    for ccx, ccy, a0 in ((c, -c, 270.0), (c, c, 0.0), (-c, c, 90.0), (-c, -c, 180.0)):
        for i in range(n + 1):
            ang = radians(a0 + 90.0 * i / n)
            pts.append((ccx + r * cos(ang), ccy + r * sin(ang)))
    return pts

taper  = (TOP - BOT) / 2.0 / H                  # half-width growth per mm of height
w_mid  = BOT + 2.0 * taper * LIP_Z              # outer width at the shoulder
wi_bot = BOT - 2.0 * WALL + 2.0 * taper * FLOOR
wi_top = BOT - 2.0 * WALL + 2.0 * taper * (H + 5.0)

# ---- outer body: bottom -> shoulder -> flared rim ----
outer = (
    cq.Workplane("XY").polyline(rrect(BOT, 6.0), close=True)
    .workplane(offset=LIP_Z)
    .polyline(rrect(w_mid, 9.7), close=True)
    .workplane(offset=H - LIP_Z)
    .polyline(rrect(LIP_TOP, 10.5), close=True)
    .loft(ruled=True)
)

# ---- inner cavity: same taper, uniform wall, runs out above the rim ----
inner = (
    cq.Workplane("XY").workplane(offset=FLOOR)
    .polyline(rrect(wi_bot, 3.6), close=True)
    .workplane(offset=H + 5.0 - FLOOR)
    .polyline(rrect(wi_top, 8.0), close=True)
    .loft(ruled=True)
)

pot = outer.cut(inner)

# ---- drainage: four corner holes plus one central hole ----
drains = (
    cq.Workplane("XY").workplane(offset=-1.0)
    .pushPoints([(11, 11), (-11, 11), (11, -11), (-11, -11)]).circle(2.5)
    .extrude(FLOOR + 2.0)
    .union(
        cq.Workplane("XY").workplane(offset=-1.0).circle(3.5).extrude(FLOOR + 2.0)
    )
)

pot = pot.cut(drains)

result = pot
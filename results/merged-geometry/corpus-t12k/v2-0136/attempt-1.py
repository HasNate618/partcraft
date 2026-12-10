import cadquery as cq

# Toilet-brush drip catcher / holder
# One-piece: wide catch saucer at the bottom, brush cup lifted on 3 legs,
# perforated funnel floor drains drips into the saucer below.

SAUCER_R = 55.0
SAUCER_H = 20.0
WALL = 3.0
INNER_R = SAUCER_R - WALL

COL_R = 10.0
COL_H = 15.0

CUP_R = 39.0
CUP_IN = 36.4
CUP_TOP = 118.0
K = 1.2072           # funnel slope (50 deg from horizontal -> 40 deg overhang)

def funnel_z(r):
    return COL_H + (r - COL_R) * K

# ---- saucer with pour notch ----
saucer = (
    cq.Workplane("XY").circle(SAUCER_R).extrude(SAUCER_H)
    .faces(">Z").workplane().circle(INNER_R).cutBlind(-(SAUCER_H - WALL))
)
notch = (
    cq.Workplane("XZ").center(52.0, 21.0).circle(9.0).extrude(11.0, both=True)
)
saucer = saucer.cut(notch)

# ---- central support column for the funnel ----
column = cq.Workplane("XY").circle(COL_R).extrude(COL_H)

# ---- funnel floor (drain tray the brush stands on) ----
funnel_pts = [
    (COL_R, COL_H - 4.0),
    (COL_R, COL_H),
    (CUP_R, funnel_z(CUP_R)),
    (CUP_R, funnel_z(CUP_R) - 4.0),
]
funnel = (
    cq.Workplane("XZ").polyline(funnel_pts).close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---- cup wall ----
wall = (
    cq.Workplane("XY").workplane(offset=45.0)
    .circle(CUP_R).circle(CUP_IN).extrude(CUP_TOP - 45.0)
)

# ---- three legs ----
leg = (
    cq.Workplane("XZ")
    .polyline([(36.8, 58.0), (40.0, 58.0), (50.5, 3.0), (44.5, 3.0)]).close()
    .extrude(4.5, both=True)
)
legs = None
for a in (90.0, 210.0, 330.0):
    l = leg.rotate((0, 0, 0), (0, 0, 1), a)
    legs = l if legs is None else legs.union(l)

body = saucer.union(column).union(funnel).union(wall).union(legs)

# ---- drainage holes through the funnel ----
drains = None
for i in range(6):
    a = i * 60.0
    h = (
        cq.Workplane("XY")
        .center(15.0, 0).circle(3.0)
        .extrude(20.0)
        .translate((0, 0, 12.0))
        .rotate((0, 0, 0), (0, 0, 1), a)
    )
    drains = h if drains is None else drains.union(h)

body = body.cut(drains)

# ---- soften the rim ----
body = body.faces(">Z").edges().chamfer(0.8)

result = body
import cadquery as cq
from math import cos, sin, radians

# ---------------------------------------------------------------- parameters
GAP      = 41.5     # clear opening over the door (fits doors ~30-40 mm)
WALL_OUT = 7.0      # outer (hall side) leg thickness
WALL_IN  = 8.0      # inner (room side) leg thickness
TOP_T    = 8.0      # bridge thickness (sits on the door top)
LEN_OUT  = 50.0     # outer leg drop below the door top
LEN_IN   = 120.0    # inner leg drop below the door top
W_ID     = 110.0    # overall width along the door top edge

HOOK_R    = 7.0     # horn half thickness
HOOK_ANG  = 50.0    # horn rise angle
HOOK_LEN  = 44.0    # horn length along its axis
HOOK_BASE = (48.5, -55.0)   # (y, z) of the horn root centre, buried in the leg
HOOK_W    = 22.0    # horn width (along X)
HOOK_BEV  = 2.0     # 45 deg bevel on the horn ends -> support free on its side
HOOK_CX   = [22.0, 55.0, 88.0]

# ---------------------------------------------------------------- main "C" body
prof_pts = [
    (-WALL_OUT, -LEN_OUT),          # outer leg, bottom outboard corner
    (-WALL_OUT, TOP_T),             # outer face up to the bridge top
    (GAP + WALL_IN, TOP_T),         # bridge top, across to the inner leg
    (GAP + WALL_IN, -LEN_IN),       # inner leg, room-side face down
    (GAP, -LEN_IN),                 # inner leg, door-side face (bottom)
    (GAP, 0.0),                     # back up to the bridge underside
    (0.0, 0.0),                     # bridge underside, across the door gap
    (0.0, -LEN_OUT),                # outer leg, door-side face
]

body = (cq.Workplane("YZ")
        .polyline(prof_pts).close()
        .extrude(W_ID))

# ---------------------------------------------------------------- horns
a = radians(HOOK_ANG)
d = (cos(a), sin(a))          # along the horn axis (out into the room and up)
n = (-sin(a), cos(a))         # perpendicular to the axis

A  = HOOK_BASE
T  = (A[0] + HOOK_LEN * d[0], A[1] + HOOK_LEN * d[1])
P1 = (A[0] + HOOK_R * n[0], A[1] + HOOK_R * n[1])
P2 = (A[0] - HOOK_R * n[0], A[1] - HOOK_R * n[1])
T1 = (T[0] + HOOK_R * n[0], T[1] + HOOK_R * n[1])
T2 = (T[0] - HOOK_R * n[0], T[1] - HOOK_R * n[1])
midT = (T[0] + HOOK_R * d[0], T[1] + HOOK_R * d[1])   # tip cap
midA = (A[0] - HOOK_R * d[0], A[1] - HOOK_R * d[1])   # root cap, buried

for cx in HOOK_CX:
    x0 = cx - HOOK_W / 2.0
    x1 = cx + HOOK_W / 2.0
    horn = (cq.Workplane("YZ", origin=(x0, 0, 0))
            .moveTo(*P1)
            .lineTo(*T1)                     # upper flank
            .threePointArc(midT, T2)         # rounded tip
            .lineTo(*P2)                     # underside flank
            .threePointArc(midA, P1)         # root cap
            .close()
            .extrude(HOOK_W))
    # 45 deg bevels on both ends: in the print orientation the horn then grows
    # gradually layer by layer instead of starting as an unsupported island
    for xe in (x0, x1):
        horn = horn.edges(cq.selectors.BoxSelector((xe - 0.05, -500, -500),
                                                   (xe + 0.05, 500, 500))).chamfer(HOOK_BEV)
    body = body.union(horn)

# ---------------------------------------------------------------- soften the edges running along the door width
body = body.edges("|X").fillet(2.0)

# ---------------------------------------------------------------- chamfer the two end faces (45 deg, print friendly)
for xe in (0.0, W_ID):
    body = body.edges(cq.selectors.BoxSelector((xe - 0.05, -500, -500),
                                               (xe + 0.05, 500, 500))).chamfer(1.2)

result = body
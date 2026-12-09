import cadquery as cq

# ---------------- parameters (mm) ----------------
L = 400.0            # length (X)
W = 100.0            # width  (Y, front-to-back of the trough)
H = 90.0             # height (Z)
T_WALL = 3.0
T_FLOOR = 4.0

RAIL_W = 40.0        # rail size -> clear channel width
HOOK_T = 3.0         # hook wall thickness
HOOK_D = 60.0        # downward hook channel depth (from the rim)
DRAIN_D = 6.0
N_DRAIN = 4

# ---------------- trough body ----------------
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
cavity = (
    cq.Workplane("XY")
    .workplane(offset=T_FLOOR)
    .rect(L - 2.0 * T_WALL, W - 2.0 * T_WALL)
    .extrude(H + 1.0)
)
body = body.cut(cavity)

# ---------------- rear hook channel (C profile swept along X) ----------------
back_out = -W / 2.0                 # -50  outer surface of the back wall
chan_in = back_out - RAIL_W         # -90  inner face of hook plate
hook_out = chan_in - HOOK_T         # -93  outer face of hook plate
bridge_bot = H - HOOK_T             # 87   underside of the bridge
hook_bot = H - HOOK_D               # 30   lower edge of hook plate
embed = back_out + 2.0              # 2 mm overlap into the back wall

prof = [
    (embed, bridge_bot),
    (chan_in, bridge_bot),
    (chan_in, hook_bot),
    (hook_out, hook_bot),
    (hook_out, H),
    (embed, H),
]
hook = (
    cq.Workplane("YZ")
    .polyline(prof)
    .close()
    .extrude(L / 2.0, both=True)
)

# end caps close the channel ends -> rigid C-frame hook (rail still enters from below)
cap = (
    cq.Workplane("YZ")
    .polyline(prof)
    .close()
    .extrude(T_WALL)
)
planter = (
    body.union(hook)
    .union(cap.translate((L / 2.0 - T_WALL, 0, 0)))
    .union(cap.translate((-L / 2.0, 0, 0)))
)

# ---------------- drain holes in the floor ----------------
drains = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints([(-150.0, 0.0), (-50.0, 0.0), (50.0, 0.0), (150.0, 0.0)])
    .circle(DRAIN_D / 2.0)
    .extrude(T_FLOOR + 2.0)
)
result = planter.cut(drains)
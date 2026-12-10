import cadquery as cq

# ---------------- parameters (mm) ----------------
L = 240.0          # outside length  (X)  [temporary fit test]
W = 100.0          # outside width   (Y)
H = 90.0           # outside depth/height (Z)
T = 3.0            # wall thickness
FLOOR = 4.0        # floor thickness

RAIL = 40.0        # rail size the hook must grip
CLR = 1.0          # running clearance inside the hook channel
HOOK_T = 3.0       # hook wall / top plate thickness
HOOK_DEPTH = 60.0  # channel depth measured down from the rim
DRAIN_D = 6.0      # drain hole diameter

back_out = -W / 2.0                 # -50  outer face of planter back wall
back_in = -W / 2.0 + T              # -47  inner face of planter back wall
chan_in = back_out - (RAIL + CLR)   # -91  inner face of hook outer wall
hook_out = chan_in - HOOK_T         # -94  outer face of hook outer wall


def block(x0, x1, y0, y1, z0, z1):
    """Axis aligned solid box between two corners."""
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .center((x0 + x1) / 2.0, (y0 + y1) / 2.0)
        .box(x1 - x0, y1 - y0, z1 - z0, centered=(True, True, False))
    )


# 1) shell: outer block minus the planting cavity (3 mm walls, 4 mm floor)
body = block(-L / 2, L / 2, -W / 2, W / 2, 0.0, H)
cavity = block(-L / 2 + T, L / 2 - T, -W / 2 + T, W / 2 - T, FLOOR, H + 1.0)
body = body.cut(cavity)

# 2) rear hook: top plate bridging back over the channel + outer hook wall,
#    forming a channel that opens downward (60 mm deep, 41 mm wide for a 40 mm rail)
body = body.union(block(-L / 2, L / 2, hook_out, back_in, H - HOOK_T, H))
body = body.union(block(-L / 2, L / 2, hook_out, chan_in, H - HOOK_DEPTH, H))

# 3) four 6 mm drain holes through the floor
drains = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints([(-150, 0), (-50, 0), (50, 0), (150, 0)])
    .circle(DRAIN_D / 2.0)
    .extrude(FLOOR + 2.0)
)
body = body.cut(drains)

result = body
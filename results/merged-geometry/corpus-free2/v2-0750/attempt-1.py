import cadquery as cq

# ---- Parameters (mm) ----
L, W, H = 250.0, 90.0, 60.0     # length (X), depth (Y), overall height (Z)
BASE_T = 5.0                    # base thickness
WALL_T = 2.0                    # side wall thickness
RAIL_H = 15.0                   # front rail height above base
BACK_T = 3.0                    # back plate thickness
DRAIN_D = 6.0                   # drainage hole diameter
SLOT_L, SLOT_W = 30.0, 8.0      # hook slot length / width

# ---- Base plate: 250 x 90 x 5 ----
base = cq.Workplane("XY").box(L, W, BASE_T, centered=(True, False, False))

# ---- Back plate: 250 x 3 x 60, carries the hook slots ----
back = cq.Workplane("XY").box(L, BACK_T, H, centered=(True, False, False))

# ---- Front rail: 2 mm thick, 15 mm tall above the base ----
rail = (
    cq.Workplane("XY")
    .box(L, WALL_T, RAIL_H, centered=(True, False, False))
    .translate((0, W - WALL_T, BASE_T))
)

# ---- Side walls: 2 mm thick, top ramps from rail height (front) to 60 (back) ----
profile = [(0.0, 0.0), (W, 0.0), (W, BASE_T + RAIL_H), (0.0, H)]
wall_right = (
    cq.Workplane("YZ").polyline(profile).close().extrude(WALL_T)
    .translate((L / 2.0 - WALL_T, 0, 0))
)
wall_left = (
    cq.Workplane("YZ").polyline(profile).close().extrude(WALL_T)
    .translate((-L / 2.0, 0, 0))
)

body = base.union(back).union(rail).union(wall_right).union(wall_left)

# ---- Four 6 mm drainage holes through the base ----
drains = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints([(-60.0, 45.0), (-20.0, 45.0), (20.0, 45.0), (60.0, 45.0)])
    .circle(DRAIN_D / 2.0)
    .extrude(BASE_T + 2.0)
)

# ---- Two 30 x 8 mm hook slots through the back plate ----
result = body.cut(drains)
for cx in (-70.0, 70.0):
    slot = (
        cq.Workplane("XZ", origin=(0, 10, 0))
        .center(cx, 48.0)
        .slot2D(SLOT_L, SLOT_W)
        .extrude(20.0)
    )
    result = result.cut(slot)

result = result.clean()
import cadquery as cq

OD = 95.0
H = 25.0
WALL = 2.5
FLOOR = 3.0
RIM_H = 5.0
RIM_WALL = 5.0

R_OUT = OD / 2.0
R_CAV = R_OUT - WALL
R_RIM = R_OUT - RIM_WALL

RIDGE_W = 3.0
RIDGE_H = 3.0
GAP = 4.0
PITCH = RIDGE_W + GAP
N_RIDGE = 4

# --- outer shell ---------------------------------------------------------
body = cq.Workplane("XY").circle(R_OUT).extrude(H)

# --- main bore (leaves 3 mm floor, 2.5 mm walls) -------------------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(R_CAV)
    .extrude(H - FLOOR + 1.0)
)

# --- top rim band: last 5 mm of wall is 5 mm thick -----------------------
rim_bore = (
    cq.Workplane("XY")
    .workplane(offset=H - RIM_H)
    .circle(R_RIM)
    .extrude(RIM_H + 1.0)
)

dish = body.cut(cavity).cut(rim_bore)

# --- four 3 mm tall ridges across the base, 4 mm gaps --------------------
clip = cq.Workplane("XY").circle(R_CAV).extrude(H + 5.0)

offsets = [(i - (N_RIDGE - 1) / 2.0) * PITCH for i in range(N_RIDGE)]

for y in offsets:
    ridge = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR - 0.5)
        .center(0, y)
        .rect(2.0 * R_CAV, RIDGE_W)
        .extrude(RIDGE_H + 0.5)
        .intersect(clip)
    )
    dish = dish.union(ridge)

result = dish
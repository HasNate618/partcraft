import cadquery as cq
from math import radians, tan, sin

# ---------------- parameters (mm) ----------------
W        = 200.0   # overall width (X)
BASE_D   = 100.0   # base depth (Y)
BASE_H   = 30.0    # base height (Z)
WALL     = 5.0     # shell wall thickness
FLOOR    = 3.0     # base floor thickness
PLATE_T  = 5.0     # back plate thickness
PLATE_H  = 140.0   # back plate height above base top
ANG      = 65.0    # back plate angle from horizontal
LIP_H    = 10.0    # retaining lip height
LIP_T    = 10.0    # retaining lip thickness
TAB_T    = 8.0     # tablet thickness
CLEAR    = 1.0     # tablet fit clearance
SLOT_W   = 6.0     # cable slot width
SLOT_H   = 20.0    # cable slot height
SLOT_Z0  = 36.0    # slot bottom above table
SLOT_X   = 45.0    # slot centre offset from mid-plane
FILL_D   = 30.0    # sand/weight fill port diameter

a   = radians(ANG)
run = 1.0 / tan(a)              # horizontal run per unit rise
tr  = TAB_T / sin(a)            # tablet bottom face depth

y_tab_front = LIP_T + CLEAR                 # 11.0
y_tab_back  = y_tab_front + tr              # plate front face at base top
y_f0        = y_tab_back - BASE_H * run     # plate front face at z = 0
z_top       = BASE_H + PLATE_H              # 170
y_ft        = y_f0 + z_top * run            # plate front face at top
off         = PLATE_T / sin(a)              # horizontal offset to back face

# ---------------- base block ----------------
base = (
    cq.Workplane("XY")
    .box(W, BASE_D, BASE_H, centered=(True, True, False))
    .translate((0, BASE_D / 2.0, 0))
)

# ---------------- angled back plate ----------------
plate = (
    cq.Workplane("YZ")
    .polyline([(y_f0, 0.0), (y_ft, z_top), (y_ft + off, z_top), (y_f0 + off, 0.0)])
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
)

# ---------------- retaining lip ----------------
lip = (
    cq.Workplane("XY")
    .box(W, LIP_T, LIP_H, centered=(True, True, False))
    .translate((0, LIP_T / 2.0, BASE_H))
)

# ---------------- hollow cavity (5 mm walls, 3 mm floor) ----------------
cavity = (
    cq.Workplane("XY")
    .box(W - 2 * WALL, BASE_D - 2 * WALL, BASE_H - FLOOR - WALL, centered=(True, True, False))
    .translate((0, BASE_D / 2.0, FLOOR))
)

# ---------------- fill port in base top wall ----------------
fill = (
    cq.Workplane("XY", origin=(0, 62.0, BASE_H - WALL - 5.0))
    .circle(FILL_D / 2.0)
    .extrude(WALL + 10.0)
)

# ---------------- two cable slots through back plate ----------------
slots = []
for sx in (-SLOT_X, SLOT_X):
    slots.append(
        cq.Workplane("XY")
        .box(SLOT_W, 37.0, SLOT_H)
        .translate((sx, 31.5, SLOT_Z0 + SLOT_H / 2.0))
    )

result = base.union(plate).union(lip).cut(cavity).cut(fill)
for s in slots:
    result = result.cut(s)
result = result.clean()
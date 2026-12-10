import cadquery as cq

# ---------------- parameters (mm) ----------------
L        = 340.0   # base length  (roll axis direction, X)
W        = 158.0   # base width   (Y)
BASE_T   = 6.0     # base plate thickness
TROUGH_L = 310.0   # trough length -> takes rolls up to 300 mm wide
X0       = (L - TROUGH_L) / 2.0

INNER_R  = 28.0    # cradle radius (rolls up to ~56 mm dia.)
WALL_T   = 6.0
OUTER_R  = INNER_R + WALL_T
CZ       = 36.0    # cradle axis height above bed
TOP_Z    = 26.0    # height the cradle walls are trimmed to (~138 deg wrap)
RAIL_Y   = 42.5    # +/- Y offset of each cradle

END_T    = 5.0
END_H    = 16.0

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(BASE_T)
    .edges("|Z")
    .fillet(12.0)
)

# ---------------- cradle trough (hollow half-tube) ----------------
def trough(y_off):
    outer = cq.Workplane("YZ").moveTo(0, CZ).circle(OUTER_R).extrude(TROUGH_L)
    inner = cq.Workplane("YZ").moveTo(0, CZ).circle(INNER_R).extrude(TROUGH_L)
    tube = outer.cut(inner)
    # trim the open top so the cradle is self-supporting when printed
    cutter = cq.Workplane("XY").box(1200, 1200, 400).translate((0, 0, TOP_Z + 200))
    tube = tube.cut(cutter)
    return tube.translate((X0, y_off, 0))

part = base.union(trough(RAIL_Y)).union(trough(-RAIL_Y))

# ---------------- closed ends (stop rolls sliding out) ----------------
wall_a = (
    cq.Workplane("XY")
    .box(END_T, W, END_H)
    .translate((X0 + END_T / 2.0, 0, END_H / 2.0))
)
wall_b = (
    cq.Workplane("XY")
    .box(END_T, W, END_H)
    .translate((L - X0 - END_T / 2.0, 0, END_H / 2.0))
)

result = part.union(wall_a).union(wall_b)
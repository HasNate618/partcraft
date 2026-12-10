import cadquery as cq

# ---------------- parameters (mm) ----------------
L        = 246.0   # base length  (along the roll axis, X)
W        = 156.0   # base width   (Y)
BASE_T   = 6.0     # base plate thickness
CORNER_R = 8.0

TROUGH_L = 236.0   # cradle length
X0       = (L - TROUGH_L) / 2.0

INNER_R  = 28.0    # cradle radius -> rolls up to ~56 mm diameter
WALL_T   = 6.0
OUTER_R  = INNER_R + WALL_T
CZ       = 36.0    # cradle axis height above the bed
TOP_Z    = 26.0    # cradle walls trimmed here (~138 deg wrap, prints clean)
RAIL_Y   = 42.5    # +/- Y offset of the two cradles

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(BASE_T)
    .edges("|Z")
    .fillet(CORNER_R)
    .translate((L / 2.0, 0, 0))
)

# ---------------- one cradle (hollow half tube) ----------------
def trough(y_off):
    outer = cq.Workplane("YZ").moveTo(0, CZ).circle(OUTER_R).extrude(TROUGH_L)
    inner = cq.Workplane("YZ").moveTo(0, CZ).circle(INNER_R).extrude(TROUGH_L)
    tube = outer.cut(inner)
    # trim the open top so the shell is self-supporting when printed
    cutter = cq.Workplane("XY").box(1400, 1400, 400).translate((0, 0, TOP_Z + 200))
    tube = tube.cut(cutter)
    return tube.translate((X0, y_off, 0))

result = base.union(trough(RAIL_Y)).union(trough(-RAIL_Y))
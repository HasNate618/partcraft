import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 120.0   # overall width (X)
D        = 90.0    # base depth (Y)
H        = 70.0    # overall height, top of back wall (Z)
BASE_T   = 6.0     # base plate thickness
WALL_T   = 4.0     # wall / lip thickness
LIP_H    = 14.0    # front lip height above the table
SLOT_W   = 8.0     # charging-cable opening width
SLOT_H   = 26.0    # cable opening height above the deck
R_TOP    = 1.5     # rounding of the back wall's top (phone lean) edge
R_LIP    = 1.0     # rounding of the lip's top edge

# base plate, 120 x 90 x 6, sitting on Z = 0
base = cq.Workplane("XY").box(W, D, BASE_T, centered=(True, True, False))

# back wall, 4 mm thick, full width, top at 70 mm
wall = (
    cq.Workplane("XY")
    .box(W, WALL_T, H - BASE_T, centered=(True, True, False))
    .translate((0.0, (D - WALL_T) / 2.0, BASE_T))
    .faces(">Z").edges().fillet(R_TOP)
)

# front lip, 4 mm thick, full width, top at 14 mm
lip = (
    cq.Workplane("XY")
    .box(W, WALL_T, LIP_H - BASE_T, centered=(True, True, False))
    .translate((0.0, -(D - WALL_T) / 2.0, BASE_T))
    .faces(">Z").edges().fillet(R_LIP)
)

stand = base.union(wall).union(lip)

# charging-cable opening in the back wall, open at deck level
slot = (
    cq.Workplane("XY")
    .box(SLOT_W, WALL_T + 4.0, SLOT_H, centered=(True, True, False))
    .translate((0.0, (D - WALL_T) / 2.0, BASE_T))
)
stand = stand.cut(slot)

result = stand
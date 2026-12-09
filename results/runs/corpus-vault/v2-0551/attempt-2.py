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

# 45-degree foot locator rib on the deck.  A phone leaning at 45 deg touches the
# back wall's top edge at (y = 41, z = 70); 64 mm of rise means 64 mm of run, so
# its bottom edge lands on the deck at y = 41 - 64 = -23.  The rib's rear face
# sits exactly there, making the 45 deg viewing angle repeatable.
RIB_Y  = -23.0   # y of the rib's rear face  (= 45 deg foot position)
RIB_T  = 3.0     # rib thickness in Y
RIB_H  = 2.0     # rib height above the deck
rib = (
    cq.Workplane("XY")
    .box(W - 2.0 * WALL_T, RIB_T, RIB_H, centered=(True, True, False))
    .translate((0.0, RIB_Y + RIB_T / 2.0, BASE_T))
    .faces(">Z").edges().fillet(0.8)
)

stand = base.union(rib).union(wall).union(lip)

# charging-cable opening in the back wall, open at deck level
slot = (
    cq.Workplane("XY")
    .box(SLOT_W, WALL_T + 4.0, SLOT_H, centered=(True, True, False))
    .translate((0.0, (D - WALL_T) / 2.0, BASE_T))
)
stand = stand.cut(slot)

result = stand
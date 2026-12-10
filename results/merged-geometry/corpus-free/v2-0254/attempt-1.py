import cadquery as cq

# ---- parameters (mm) ----
W        = 60.0    # outer square
H        = 110.0   # overall height
R        = 8.0     # outer corner radius (vertical edges)
WALL     = 2.5     # side wall thickness
FLOOR    = 3.0     # base thickness
SLOT_W   = 5.0     # phone slot width
SLOT_D   = 40.0    # phone slot depth from top rim

# ---- outer shell with 8 mm rounded corners ----
outer = (
    cq.Workplane("XY")
    .rect(W, W)
    .extrude(H)
    .edges("|Z")
    .fillet(R)
)

# ---- inner cavity (2.5 mm walls, 3 mm floor) ----
inner = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(W - 2 * WALL, W - 2 * WALL)
    .extrude(H)               # runs past the rim, opened after cut
    .edges("|Z")
    .fillet(R - WALL)
)

cup = outer.cut(inner)

# ---- 5 mm wide x 40 mm deep phone slot in the +Y side wall ----
# wall occupies y = 27.5 .. 30.0 ; slot cuts clean through it and open at the rim
slot = (
    cq.Workplane("XY")
    .workplane(offset=H - SLOT_D)
    .center(0, W / 2 - WALL / 2)      # centred on the wall mid-thickness (y = 28.75)
    .rect(SLOT_W, WALL + 4.0)         # 4 mm oversize through the wall
    .extrude(SLOT_D + 2.0)            # through the top rim
)

cup = cup.cut(slot)

# small break on the slot's inner floor edge for a smooth phone seat
cup = cup.edges(
    cq.selectors.NearestToPointSelector((0, W / 2 - WALL - 0.001, H - SLOT_D))
).fillet(0.6)

result = cup
import cadquery as cq

# ---------------- parameters (mm) ----------------
OD          = 90.0     # outer diameter
H           = 40.0     # overall height
WALL        = 5.0      # wall thickness
BASE        = 8.0      # base / floor thickness
SLOT_W      = 12.0     # phone slot width
SLOT_D      = 30.0     # phone slot depth (from top face)
WELL_D      = 20.0     # pen well diameter
WELL_DEPTH  = 30.0     # pen well depth (from top face)
F           = 3.0      # fillet radius

R_OUT   = OD / 2.0            # 45
R_CAV   = R_OUT - WALL        # 40  -> 5 mm outer wall
R_WELL  = WELL_D / 2.0        # 10
R_COL   = R_WELL + WALL       # 15  -> central column, 5 mm wall around the well
Z_SLOT  = H - SLOT_D          # 10  -> slot floor
Z_WELL  = H - WELL_DEPTH      # 10  -> well floor

# ---------------- body ----------------
part = cq.Workplane("XY").circle(R_OUT).extrude(H)
part = part.edges(">Z").fillet(F)      # rounded top rim
part = part.edges("<Z").fillet(F)      # rounded bottom rim

# cup cavity: annular, 5 mm walls, 8 mm base, open top
part = part.cut(
    cq.Workplane("XY").workplane(offset=BASE).circle(R_CAV).extrude(H - BASE + 2.0)
)

# central column that carries the pen well (5 mm wall around the well)
col = (
    cq.Workplane("XY")
    .workplane(offset=BASE - 1.0)
    .circle(R_COL)
    .extrude(H - BASE + 1.0)
    .edges(">Z")
    .fillet(F)                          # rounded column rim
)
part = part.union(col)

# round the two concave edges of the cup floor (r40 outer, r15 at column)
floor_sel = cq.selectors.BoxSelector((-1.0, -1.0, BASE - 0.6), (1.0, 1.0, BASE + 0.6))
part = part.edges(floor_sel).fillet(F)

# ---------------- phone slot across the top ----------------
slot = (
    cq.Workplane("XY")
    .workplane(offset=Z_SLOT)
    .box(OD + 20.0, SLOT_W, SLOT_D + 10.0, centered=(True, True, False))
)
part = part.cut(slot)

# ---------------- pen well ----------------
well = (
    cq.Workplane("XY")
    .workplane(offset=Z_WELL)
    .circle(R_WELL)
    .extrude(WELL_DEPTH + 5.0)
)
part = part.cut(well)

result = part
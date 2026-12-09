import cadquery as cq

H = 40.0          # overall height
R = 45.0          # 90 mm diameter
SLOT_W = 12.0     # phone slot width
SLOT_D = 30.0     # phone slot depth from top
WELL_R = 10.0     # 20 mm pen well
WELL_DEPTH = 30.0 # pen well depth from top
WELL_X = -25.0    # well centred in the half left beside the slot
F = 3.0           # fillet radius

# --- main body: solid 90 dia x 40 tall cylinder (no hidden hollows) ---
body = cq.Workplane("XY").circle(R).extrude(H)

# --- phone slot: 12 wide, cut right across the top, 30 deep ---
slot = (
    cq.Workplane("XY")
    .box(SLOT_W, 2 * R + 20.0, SLOT_D + 6.0, centered=(True, True, False))
    .translate((0.0, 0.0, H - SLOT_D))
)
solid = body.cut(slot)

# --- pen well: 20 dia x 30 deep, offset beside the slot ---
well = (
    cq.Workplane("XY")
    .circle(WELL_R)
    .extrude(WELL_DEPTH + 6.0)
    .translate((WELL_X, 0.0, H - WELL_DEPTH))
)
solid = solid.cut(well)

# --- 3 mm rounding on all edges ---
solid = solid.edges().fillet(F)
result = solid
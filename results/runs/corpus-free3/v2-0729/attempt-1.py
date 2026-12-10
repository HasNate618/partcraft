import cadquery as cq

# ---- parameters (mm) ----
L         = 80.0   # plate length  (X)
W         = 30.0   # plate width   (Y)
T         = 4.0    # plate thickness / print height (Z)
FLANGE_W  = 10.0   # mounting flange strip along Y
SLOT_W    = 4.0    # cable slot width
PITCH     = 7.0    # slot centre-to-centre spacing
N_SLOTS   = 7
SLOT_DEPTH= W - FLANGE_W        # 20 mm deep, open at the free edge
HOLE_D    = 3.0
HOLE_SPACING = 50.0
TIP_CH    = 0.8    # entry chamfer on the finger tips

# ---- base plate -------------------------------------------------------
plate = cq.Workplane("XY").box(L, W, T, centered=False)

# ---- comb slots (cut right through the thickness, open at y = W) ------
span = (N_SLOTS - 1) * PITCH + SLOT_W          # 46 mm
x0   = (L - span) / 2.0                        # 17 mm end blocks
for i in range(N_SLOTS):
    xc = x0 + SLOT_W / 2.0 + i * PITCH
    cutter = (
        cq.Workplane("XY")
        .box(SLOT_W, SLOT_DEPTH + 2.0, T + 2.0)
        .translate((xc, FLANGE_W - 1.0 + (SLOT_DEPTH + 2.0) / 2.0, T / 2.0))
    )
    plate = plate.cut(cutter)

# ---- chamfered finger tips for easy cable insertion -------------------
plate = (
    plate.edges(cq.selectors.BoxSelector((0, W - 0.6, -1), (L, W + 1, T + 1)))
         .edges("|Z")
         .chamfer(TIP_CH)
)

# ---- two 3 mm mounting holes, 50 mm apart, in the flange --------------
hx = (L - HOLE_SPACING) / 2.0                   # 15 mm and 65 mm
for xh in (hx, hx + HOLE_SPACING):
    plate = plate.cut(
        cq.Workplane("XY").cylinder(T + 2.0, HOLE_D / 2.0)
                          .translate((xh, FLANGE_W / 2.0, T / 2.0))
    )

result = plate
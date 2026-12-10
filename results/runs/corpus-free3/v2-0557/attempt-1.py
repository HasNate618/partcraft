import cadquery as cq

# ---- parameters -------------------------------------------------
W, D, H = 180.0, 100.0, 20.0      # outer envelope
FLOOR   = 4.0                     # floor thickness
WALL    = 4.0                     # wall thickness
LIP     = 12.0                    # lip height around three sides
R_OUT   = 8.0                     # outer corner radius
R_IN    = R_OUT - WALL            # 4.0 inner corner radius
SLOT_W  = 10.0                    # cable slot width

# ---- outer shell (full 20 mm height) ----------------------------
outer = (
    cq.Workplane("XY")
    .rect(W, D)
    .extrude(H)
    .edges("|Z")
    .fillet(R_OUT)
)

# ---- interior cavity (everything above the 4 mm floor) ----------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(W - 2 * WALL, D - 2 * WALL)
    .extrude(H)
    .edges("|Z")
    .fillet(R_IN)
)

body = outer.cut(cavity)

# ---- drop the front + both ends to the 12 mm lip, keep back wall full height ----
band = (
    cq.Workplane("XY")
    .workplane(offset=LIP)
    .rect(W, D)
    .extrude(H - LIP)
    .edges("|Z")
    .fillet(R_OUT)
    .cut(cavity)          # ring of material above the lip line
)
# slab covering everything behind y = D/2 - WALL  -> stays full height
slab = (
    cq.Workplane("XY")
    .workplane(offset=LIP)
    .box(W + 8, 14, H - LIP + 8, centered=(True, True, False))
    .translate((0, D / 2 - WALL + 7, 0))
)
band = band.cut(slab)
body = body.cut(band)

# ---- soften the wall / floor junction inside ---------------------
inner_bottom = body.edges().filter(lambda e: abs(e.Center().z - FLOOR) < 1e-6)
body = inner_bottom.fillet(2.0)

# ---- cable slot, 10 mm wide, through one end wall ----------------
slot = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .center(-W / 2 + WALL / 2, 0)
    .box(WALL + 6, SLOT_W, LIP + 1, centered=(True, True, False))
)
body = body.cut(slot)

result = body
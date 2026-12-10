import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 120.0, 40.0, 25.0      # overall length, width, height
DECK = 20.0                      # main deck height; + 5 mm lip = 25 overall
LIP_W, LIP_H = 5.0, 5.0          # raised lip along the front long edge
G_W, G_D = 8.0, 10.0             # groove width / depth
G_X = (15.0, 45.0, 75.0)         # groove centres, 30 mm apart
TRAY_D = 3.0                     # drip tray recess depth
TRAY_W = 30.0                    # drip tray width across the part (Y)
TRAY_L = 30.0                    # drip tray length (X)
TRAY_END = 5.0                   # end rim at the outer end

# ---------------- body ----------------
body = cq.Workplane("XY").box(L, W, DECK, centered=(False, False, False))

# raised lip along the front edge (full length)
body = body.union(
    cq.Workplane("XY")
    .box(L, LIP_W, LIP_H, centered=(False, False, False))
    .translate((0, 0, DECK))
)

# three grooves, open to the back face, cut 10 mm into the deck
for xc in G_X:
    body = body.cut(
        cq.Workplane("XY")
        .box(G_W, W - LIP_W + 10.0, 20.0, centered=(False, False, False))
        .translate((xc - G_W / 2.0, LIP_W, DECK - G_D))
    )

# drip tray recess at one end, 30 mm wide, 3 mm deep, bounded by lip + rims
tx = L - TRAY_END - TRAY_L
body = body.cut(
    cq.Workplane("XY")
    .box(TRAY_L, TRAY_W, 10.0, centered=(False, False, False))
    .translate((tx, LIP_W, DECK - TRAY_D))
)

# soften all vertical corners for a printed-in-hand feel
body = body.edges("|Z").fillet(2.0)

result = body
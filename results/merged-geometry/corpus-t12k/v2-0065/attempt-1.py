import cadquery as cq

# ---------------- dimensions (mm) ----------------
PLATE_L, PLATE_W, PLATE_T = 84.0, 45.0, 5.0   # wall plate
COMB_L, COMB_TOP        = 56.0, 15.0          # raised channel block
POCKET_R, POCKET_Z      = 3.6, 10.5           # cable pocket (7.2 dia) centre height
MOUTH_W, PITCH, N_CH    = 4.4, 10.5, 4        # snap mouth, channel pitch, count
SCREW_X, SCREW_Y        = 35.0, 13.0          # fixing positions
SCREW_D, CSK_D          = 4.2, 8.0            # clearance hole / countersink

# ---------------- wall plate ----------------
body = (cq.Workplane("XY")
        .box(PLATE_L, PLATE_W, PLATE_T, centered=(True, True, False))
        .edges("|Z").fillet(6.0))

# ---------------- raised channel block ----------------
comb = (cq.Workplane("XY")
        .box(COMB_L, PLATE_W, COMB_TOP - PLATE_T, centered=(True, True, False))
        .translate((0, 0, PLATE_T)))
body = body.union(comb)

# ---------------- cable channels + snap mouths ----------------
cutters = cq.Workplane("XY")
for i in range(N_CH):
    y = (i - (N_CH - 1) / 2.0) * PITCH
    cutters = cutters.add(cq.Solid.makeCylinder(
        POCKET_R, COMB_L + 20,
        cq.Vector(-(COMB_L + 20) / 2, y, POCKET_Z), cq.Vector(1, 0, 0)))
    cutters = cutters.add(cq.Solid.makeBox(
        COMB_L + 20, MOUTH_W, 20,
        cq.Vector(-(COMB_L + 20) / 2, y - MOUTH_W / 2, POCKET_Z)))

# ---------------- countersunk wall fixings ----------------
for sx in (-SCREW_X, SCREW_X):
    for sy in (-SCREW_Y, SCREW_Y):
        cutters = cutters.add(cq.Solid.makeCylinder(
            SCREW_D / 2, PLATE_T + 2, cq.Vector(sx, sy, -1), cq.Vector(0, 0, 1)))
        cutters = cutters.add(cq.Solid.makeCone(
            CSK_D / 2, SCREW_D / 2, (CSK_D - SCREW_D) / 2,
            cq.Vector(sx, sy, PLATE_T), cq.Vector(0, 0, -1)))

result = body.cut(cutters)
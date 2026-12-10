import cadquery as cq

# ---- parameters (mm) ---------------------------------------------------
W      = 170.0   # width along the shelf edge (X)
DEPTH  = 85.0    # footprint resting on the shelf (Y, negative = back)
H      = 90.0    # pot height above the shelf top (Z)
WALL   = 6.0
FLOOR  = 10.0
RIM_R  = 6.0     # outer vertical corner radius

# ---- pot body (sits on the shelf, y in [-85, 0], z in [0, 90]) ---------
body = (
    cq.Workplane("XY")
    .box(W, DEPTH, H, centered=(True, True, False))
    .translate((0, -DEPTH / 2.0, 0))
    .edges("|Z").fillet(RIM_R)
)

cavity = (
    cq.Workplane("XY")
    .box(W - 2 * WALL, DEPTH - 2 * WALL, H + 10, centered=(True, True, False))
    .translate((0, -DEPTH / 2.0, FLOOR))
)
body = body.cut(cavity)

# ---- drape: a thin curved skirt hanging over the shelf edge -----------
# profile drawn in the YZ plane: (y, z)
dra = (
    cq.Workplane("YZ", origin=(-W / 2.0, 0, 0))
    .moveTo(0, 30)                                            # blends into the front wall
    .spline([(6, 5), (20, -30), (32, -62), (40, -90)], includeCurrent=True)
    .lineTo(32, -90)                                          # lower edge of the band
    .spline([(24, -62), (13, -30), (1.5, 1)], includeCurrent=True)
    .lineTo(-5, 30)                                           # embedded in the front wall
    .close()
    .extrude(W)
)

part = body.union(dra)

# ---- scalloped hem: remove everything below a shallow arc -------------
hem = (
    cq.Workplane("XY")
    .box(260, 400, 100, centered=(True, True, False))
    .translate((0, -100, -125))
)
hem_cyl = cq.Workplane("XZ").moveTo(0, 45).circle(123).extrude(300, both=True)
hem = hem.cut(hem_cyl)
part = part.cut(hem)

# ---- soften the rim ---------------------------------------------------
part = part.faces(">Z").edges().fillet(1.5)

result = part
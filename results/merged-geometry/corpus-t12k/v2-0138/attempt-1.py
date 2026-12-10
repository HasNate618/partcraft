import cadquery as cq

# ---- parameters (mm) ----
L = 150.0        # base length along X
W = 50.0         # base width along Y
base_t = 4.0     # base plate thickness
wall_t = 6.0     # comb wall thickness along X
H = 28.0         # overall height (walls stand on the base)
notch_r = 4.5    # cradle radius -> grips 6-9 mm pencils / pens
notch_ys = (-14.0, 0.0, 14.0)
wall_xs = (-50.0, 50.0)

# base plate with rounded corners
base = cq.Workplane("XY").box(L, W, base_t, centered=(True, True, False))
base = base.edges("|Z").fillet(6.0)

# the two comb walls (pencils lie along X, cradled in both walls)
solid = base
for x in wall_xs:
    wall = (
        cq.Workplane("XY")
        .box(wall_t, W, H, centered=(True, True, False))
        .translate((x, 0, 0))
    )
    solid = solid.union(wall)

# semicircular cradles cut down from the top of each wall
for x in wall_xs:
    for y in notch_ys:
        cut = cq.Workplane("YZ").circle(notch_r).extrude(2 * wall_t, both=True)
        cut = cut.translate((x, y, H))
        solid = solid.cut(cut)

result = solid
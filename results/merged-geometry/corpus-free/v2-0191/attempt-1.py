import cadquery as cq

W = 240.0   # width  (X)
D = 160.0   # depth  (Y)
H = 12.0    # body height
RH = 15.0   # front ridge height
RD = 20.0   # front ridge depth
BASE = 4.0  # base plate thickness

# ---- main body slab -------------------------------------------------
body = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
# front ridge: full width, at the front edge (min Y)
ridge = (
    cq.Workplane("XY")
    .box(W, RD, RH, centered=(True, True, False))
    .translate((0, -D / 2.0 + RD / 2.0, 0))
)
result = body.union(ridge)

# ---- 5 mm radius on the top front edge of the ridge -----------------
result = result.edges(
    cq.selectors.BoxSelector((-W / 2 - 1, -D / 2 - 1, RH - 1),
                             (W / 2 + 1, -D / 2 + 2, RH + 1))
).fillet(5.0)

# soften the 3 mm lip that stands above the deck
result = result.edges(
    cq.selectors.BoxSelector((-W / 2 - 1, -D / 2 + RD - 2, H - 0.5),
                             (W / 2 + 1, -D / 2 + RD + 2, RH + 1))
).fillet(2.0)

# ---- ventilation channel across the rear: 20 mm wide, 3 mm deep -----
vent = (
    cq.Workplane("XY")
    .box(W + 4, 20.0, 3.0, centered=(True, True, False))
    .translate((0, D / 2.0 - 20.0, H - 3.0))
)
result = result.cut(vent)

# ---- four 8 mm corner pads, recessed 2 mm into the base -------------
pad = cq.Workplane("XY").circle(4.0).extrude(2.0)
pads = cq.Workplane("XY")
for sx in (-1, 1):
    for sy in (-1, 1):
        pads = pads.union(
            pad.translate((sx * (W / 2.0 - 12.0), sy * (D / 2.0 - 12.0), 0))
        )
result = result.cut(pads)

# ---- 4 mm base plate relief (lightening pocket from below) ----------
relief = (
    cq.Workplane("XY")
    .box(W - 2 * BASE, D - 2 * BASE, H - BASE, centered=(True, True, False))
    .translate((0, 0, BASE))
    .cut(cq.Workplane("XY").box(W - 2 * BASE, 24.0, H, centered=(True, True, False)))
    .cut(cq.Workplane("XY").box(24.0, D - 2 * BASE, H, centered=(True, True, False)))
)
# keep the ridge solid (it is part of the front feature)
result = result.cut(relief)
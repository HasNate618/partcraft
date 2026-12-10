import cadquery as cq

W = 240.0    # width  (X)
D = 160.0    # depth  (Y)
H = 12.0     # deck height
RH = 15.0    # front ridge height
RD = 20.0    # front ridge depth
BASE = 4.0   # base plate thickness
INSET = 3.0  # shadow step between base plate and raised deck

# ---- 4 mm base plate, full 240 x 160 footprint ----------------------
result = cq.Workplane("XY").box(W, D, BASE, centered=(True, True, False))

# ---- raised deck, 12 mm tall, inset over the base plate --------------
deck = cq.Workplane("XY").box(W - 2 * INSET, D - 2 * INSET, H, centered=(True, True, False))
result = result.union(deck)

# ---- 15 mm high front ridge, 5 mm radius on its top front edge ------
ridge = (
    cq.Workplane("XY")
    .box(W, RD, RH, centered=(True, True, False))
    .translate((0, -D / 2.0 + RD / 2.0, 0))
)
ridge = ridge.faces(">Z").edges("<Y").fillet(5.0)
result = result.union(ridge)

# ---- ventilation channel across the rear: 20 mm wide, 3 mm deep -----
channel = (
    cq.Workplane("XY")
    .box(W, 20.0, 3.0, centered=(True, True, False))
    .translate((0, D / 2.0 - INSET - 4.0 - 10.0, H - 3.0))
)
result = result.cut(channel)

# ---- four 8 mm corner pads, recessed 2 mm into the base plate -------
pads = cq.Workplane("XY")
for sx in (-1, 1):
    for sy in (-1, 1):
        pads = pads.union(
            cq.Workplane("XY")
            .circle(4.0)
            .extrude(2.0)
            .translate((sx * (W / 2.0 - 12.0), sy * (D / 2.0 - 12.0), 0))
        )
result = result.cut(pads)
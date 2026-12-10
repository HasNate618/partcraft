import cadquery as cq

L = 112.0    # overall length (X)
W = 82.0     # overall width (Y)
H = 26.0     # overall height (Z)
t = 3.0      # wall / floor thickness
rc = 12.0    # plan corner radius

# ---- open tray body -------------------------------------------------
tray = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(rc)
    .faces(">Z")
    .shell(-t)
)

# soften the rim (3 mm wall -> 1.2 mm fillet top and bottom of the rim)
tray = tray.faces(">Z").edges().fillet(1.2)

# ---- raised ribs so the sponge sits above the floor ------------------
rib_w = 3.0
rib_h = 3.0
for x in [-45.0, -27.0, -9.0, 9.0, 27.0, 45.0]:
    rib = (
        cq.Workplane("XY")
        .box(rib_w, W - 2 * t, rib_h)
        .edges("|Y")
        .fillet(0.7)
        .translate((x, 0, t + rib_h / 2))
    )
    tray = tray.union(rib)

# ---- drain holes through the floor, in the channels between ribs -----
holes = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints([(x, y) for x in (-36.0, -18.0, 0.0, 18.0, 36.0)
                 for y in (-24.0, 0.0, 24.0)])
    .circle(2.5)
    .extrude(t + 2.0)
)
tray = tray.cut(holes)

# ---- four feet so drained water can escape underneath ----------------
feet = (
    cq.Workplane("XY")
    .workplane(offset=-2.0)
    .pushPoints([(sx * (L / 2 - 12.0), sy * (W / 2 - 12.0))
                 for sx in (-1, 1) for sy in (-1, 1)])
    .circle(5.0)
    .extrude(2.5)
)
tray = tray.union(feet)

result = tray
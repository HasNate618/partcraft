import cadquery as cq

# ---- parameters (mm) ----
W  = 150.0      # overall width  (X)
L  = 215.0      # overall depth  (Y)
T  = 6.0        # wall thickness
HB = 72.0       # back wall height
HF = 24.0       # front lip height
BT = 7.0        # base thickness
RC = 16.0       # outer corner radius
FR = 4.0        # inner floor fillet

fy = -L / 2.0
by =  L / 2.0

# ---- base slab ----
base = cq.Workplane("XY").box(W, L, BT, centered=(True, True, False))

# ---- tapered side walls (profile in YZ, extruded in X) ----
prof = (
    cq.Workplane("YZ")
    .polyline([(fy, 0), (by, 0), (by, HB), (fy, HF)])
    .close()
    .extrude(T)
)
left  = prof.translate((-W / 2.0, 0, 0))
right = prof.translate(( W / 2.0 - T, 0, 0))

# ---- back wall ----
back = (
    cq.Workplane("XY")
    .box(W, T, HB, centered=(True, True, False))
    .translate((0, by - T / 2.0, 0))
)

# ---- front lip ----
front = (
    cq.Workplane("XY")
    .box(W, T, HF, centered=(True, True, False))
    .translate((0, fy + T / 2.0, 0))
)

body = base.union(left).union(right).union(back).union(front)

# ---- round the outside corners ----
prism = (
    cq.Workplane("XY")
    .placeSketch(cq.Sketch().rect(W, L).vertices().fillet(RC))
    .extrude(HB + 10)
)
body = body.intersect(prism)

# ---- soften the inside floor joint ----
sel = cq.selectors.BoxSelector(
    (-W / 2.0 + 2, fy + 2, BT - 0.5),
    ( W / 2.0 - 2, by - 2, BT + 0.5),
)
body = body.edges(sel).fillet(FR)

# ---- drainage / air vents through the floor ----
vents = (
    cq.Workplane("XY")
    .pushPoints([(-44, 0), (0, 0), (44, 0)])
    .slot2D(95, 12, 0)
    .extrude(BT + 2)
)
body = body.cut(vents)

# ---- carry handle through the back wall ----
handle = (
    cq.Workplane("XZ", origin=(0, by - T, 0))
    .center(0, HB - 26)
    .slot2D(64, 16, 0)
    .extrude(T + 2, both=True)
)
# body = body.cut(handle)

# ---- ease the bottom edge ----
body = body.faces("<Z").edges().chamfer(1.5)

result = body
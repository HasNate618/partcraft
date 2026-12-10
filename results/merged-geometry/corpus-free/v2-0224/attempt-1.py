import cadquery as cq

# ---- overall envelope -------------------------------------------------
W, D, H = 180.0, 120.0, 30.0   # tray width, depth, height
t       = 2.4                  # wall thickness
b       = 2.4                  # floor thickness
cr      = 8.0                  # outer vertical corner radius
rc      = 5.0                  # compartment corner radius
rf      = 1.5                  # compartment floor fillet
ch      = 0.5                  # top edge chamfer

# ---- outer shell ------------------------------------------------------
body = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(True, True, False))
    .edges("|Z").fillet(cr)
)

# ---- compartment layout (in outer 0..W / 0..D coordinates) ------------
# left  : one long bin for nails
# middle: two medium bins
# right : one wide bin + two small bins (screws / washers)
pockets = [
    (2.4,   2.4,  57.1, 117.6),
    (58.9,  2.4, 115.1,  61.1),
    (58.9, 62.9, 115.1, 117.6),
    (116.9, 2.4, 177.6,  61.1),
    (116.9, 62.9, 146.6, 117.6),
    (148.4, 62.9, 177.6, 117.6),
]

hz = H - b + 6.0               # cut depth, pokes above the rim
for x0, y0, x1, y1 in pockets:
    w  = x1 - x0
    h  = y1 - y0
    cx = 0.5 * (x0 + x1) - W / 2.0
    cy = 0.5 * (y0 + y1) - D / 2.0
    p = (
        cq.Workplane("XY")
        .box(w, h, hz, centered=(True, True, False))
        .translate((cx, cy, b))
    )
    p = p.edges("|Z").fillet(rc)          # rounded bin corners
    p = p.faces("<Z").edges().fillet(rf)  # filleted bin floor
    body = body.cut(p)

# soften all rim edges (outer rim + top of every divider)
body = body.faces(">Z").edges().chamfer(ch)

result = body
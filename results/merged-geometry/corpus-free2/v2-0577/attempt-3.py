import cadquery as cq

W    = 240.0   # overall width  (X) -- DIAGNOSTIC ONLY
D    = 200.0   # overall depth  (Y)
H    = 70.0    # overall height (Z)
T_TOP  = 12.0  # top plate thickness
T_WALL = 5.0   # side / back wall thickness
NOTCH_W = 50.0 # cable notch width at the back
NOTCH_H = 30.0 # cable notch height
R_CORNER = 2.4 # outer vertical corner radius
OVL = 2.0      # overlap so the union is robust

BZ = H - T_TOP            # 58 mm clear opening under the top
side_x = (W - T_WALL) / 2.0
back_y = (D - T_WALL) / 2.0

# ---- top plate ------------------------------------------------------------
top = (
    cq.Workplane("XY")
    .box(W, D, T_TOP, centered=(True, True, False))
    .translate((0, 0, BZ))
)
# shallow chamfer on the top (in-use) perimeter - also the bed-contact face
top = top.faces(">Z").edges().chamfer(1.0)

# ---- two side panels (full depth, open front) -----------------------------
sides = None
for sx in (-side_x, side_x):
    s = (
        cq.Workplane("XY")
        .box(T_WALL, D, BZ + OVL, centered=(True, True, False))
        .translate((sx, 0, 0))
    )
    sides = s if sides is None else sides.union(s)

# ---- back panel with central cable notch ----------------------------------
back = (
    cq.Workplane("XY")
    .box(W, T_WALL, BZ + OVL, centered=(True, True, False))
    .translate((0, back_y, 0))
)
notch = (
    cq.Workplane("XY")
    .box(NOTCH_W, T_WALL + 6.0, NOTCH_H + 1.0, centered=(True, True, False))
    .translate((0, back_y, -1.0))
)
back = back.cut(notch)

result = top.union(sides).union(back)

# ---- soften the four outer vertical corners -------------------------------
for (cx, cy) in ((W / 2, D / 2), (W / 2, -D / 2), (-W / 2, D / 2), (-W / 2, -D / 2)):
    sel = cq.selectors.BoxSelector(
        (cx - 1.0, cy - 1.0, -2.0), (cx + 1.0, cy + 1.0, H + 2.0)
    )
    result = result.edges(sel).fillet(R_CORNER)
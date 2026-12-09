import cadquery as cq

# ---- parameters (mm) ----
L    = 430.0    # overall length  (X)
W    = 280.0    # overall width   (Y)
H    = 55.0     # overall height  (Z)
BASE = 3.0      # base thickness
WALL = 2.5      # outer wall thickness (long walls)
DIV  = 2.5      # divider thickness
ENDW = 25.0     # closed end wall thickness
LIP  = 10.0     # lip: rim band width (from outer face inward)
LIPH = 10.0     # lip: rim band height at top of wall
CHAM = LIP - WALL          # 7.5 mm horizontal -> 45 deg self-supporting chamfer
Z_CH = H - LIPH - CHAM     # 37.5 chamfer start
Z_LT = H - LIPH            # 45   lip underside
COMPS = [60.0, 80.0, 90.0, 80.0, 60.0]

# ---- outer block ----
tray = cq.Workplane("XY").box(L, W, H, centered=(False, False, False))

# ---- five compartment pockets (cut through the top) ----
x = ENDW
for w in COMPS:
    cx = x + w / 2.0
    pocket = (cq.Workplane("XY")
              .workplane(offset=BASE)
              .center(cx, W / 2.0)
              .box(w, W - 2 * WALL, H, centered=(True, True, False)))
    tray = tray.cut(pocket)
    x += w + DIV

# ---- 10 mm lip: rim rails along both long walls (45 deg self-supporting underside) ----
def lip_rail(y_wall, inward):
    pts = [(y_wall, Z_CH),
           (y_wall + inward * CHAM, Z_LT),
           (y_wall + inward * CHAM, H),
           (y_wall, H)]
    return cq.Workplane("YZ").polyline(pts).close().extrude(L)

tray = tray.union(lip_rail(WALL, 1)).union(lip_rail(W - WALL, -1))

# ---- soften floor/wall junctions inside the compartments ----
floor_sel = cq.selectors.BoxSelector((ENDW - 1.0, 0.0, BASE - 1.0),
                                     (L - ENDW + 1.0, W, BASE + 1.0))
tray = tray.edges(floor_sel).fillet(2.0)

result = tray
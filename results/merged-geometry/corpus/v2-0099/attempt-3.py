import cadquery as cq

# ---------------- parameters (mm) ----------------
HALF_W   = 75.0               # half width along the tub rim (Y)
X_OUT, X_IN = -60.0, 50.0     # across-rim extents (X); x=0 = rim's inner edge
Z_OUT, Z_IN = 14.0, 7.0       # deck top height at outboard / inboard end
SIDE_T   = 7.0                # side rail thickness
SIDE_TOP = 24.0
LIP_OUT_T, LIP_OUT_TOP = 8.0, 28.0     # outboard soap stop
LIP_IN_T,  LIP_IN_TOP  = 8.0, 19.0     # inboard drain lip
RIB_H, RIB_W = 4.0, 4.0                # soap rest ribs
RIB_X0, RIB_X1 = -50.0, 45.0
RIB_YS = [-52.0, -26.0, 0.0, 26.0, 52.0]
G_OPEN, G_DEPTH, G_FLAT = 18.0, 6.0, 6.0   # self-centering underside V-groove
DRAIN_YS = [-39.0, -13.0, 13.0, 39.0]      # drain gaps in the inboard lip
DRAIN_W, DRAIN_Z = 14.0, 4.5

def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .center((x0 + x1) / 2.0, (y0 + y1) / 2.0)
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate((0, 0, (z0 + z1) / 2.0)))

# deck: flat underside, top sloping down toward the tub basin
deck = (cq.Workplane("XZ")
        .polyline([(X_OUT, 0), (X_IN, 0), (X_IN, Z_IN), (X_OUT, Z_OUT)])
        .close()
        .extrude(HALF_W, both=True))

# soap ribs: 4 mm slab following the deck slope, clipped to narrow bands
rib_slab = deck.translate((0, 0, RIB_H)).cut(deck)
ribs = None
for yc in RIB_YS:
    r = rib_slab.intersect(box(RIB_X0, RIB_X1, yc - RIB_W / 2, yc + RIB_W / 2, -5, 40))
    ribs = r if ribs is None else ribs.union(r)

# perimeter walls: outboard stop lip, side rails, inboard drain lip
walls = (box(X_OUT, X_OUT + LIP_OUT_T, -HALF_W, HALF_W, 10, LIP_OUT_TOP)
         .union(box(X_OUT, X_IN, HALF_W - SIDE_T, HALF_W, 10, SIDE_TOP))
         .union(box(X_OUT, X_IN, -HALF_W, -(HALF_W - SIDE_T), 10, SIDE_TOP))
         .union(box(X_IN - LIP_IN_T, X_IN, -HALF_W, HALF_W, 10, LIP_IN_TOP)))

body = deck.union(walls).union(ribs)

# self-centering 45 deg V-groove in the underside: straddles the rim's inner edge
groove = (cq.Workplane("XZ")
          .polyline([(-G_OPEN / 2, 0), (G_OPEN / 2, 0),
                     (G_FLAT / 2, G_DEPTH), (-G_FLAT / 2, G_DEPTH)])
          .close()
          .extrude(HALF_W + 10, both=True))
body = body.cut(groove)

# drain gaps (cogs) through the inboard lip
for yc in DRAIN_YS:
    body = body.cut(box(X_IN - LIP_IN_T - 1, X_IN + 1,
                        yc - DRAIN_W / 2, yc + DRAIN_W / 2, DRAIN_Z, 26))

result = body
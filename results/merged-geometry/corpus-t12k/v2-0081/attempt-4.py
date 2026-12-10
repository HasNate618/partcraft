import cadquery as cq
import math

# ---- compact cat ramp (fits a 250 x 210 x 210 mm printer) ----
L = 245.0        # run along X (foot at x=0, top at x=L)
W = 200.0        # width along Y
H = 190.0        # deck height at x=L
T_DECK = 4.0     # deck plate thickness (perpendicular)
T_WALL = 4.0     # side / back wall thickness
RAIL_W = 10.0    # side rail width
RAIL_H = 12.0    # side rail height above deck
GW = 6.0         # grip cleat width along X
GH = 3.5         # grip cleat height above deck

hyp = math.hypot(L, H)
tan_t = H / L
cos_t = L / hyp


def sz(x):
    return x * tan_t


def zi(x):
    return x * tan_t - T_DECK / cos_t


# ---- outer wedge: flat bottom, vertical back face, sloped walking surface ----
body = (
    cq.Workplane("XZ")
    .polyline([(0.0, 0.0), (L, 0.0), (L, H)])
    .close()
    .extrude(W)
    .translate((0, W, 0))
)

# ---- hollow underside: leaves 5 mm deck, 5 mm side walls, 5 mm back wall ----
yc = -60.0
xa = (yc + T_DECK / cos_t) / tan_t - 20.0
cav = (
    cq.Workplane("XZ")
    .polyline(
        [
            (xa, yc),
            (L - T_WALL, yc),
            (L - T_WALL, zi(L - T_WALL)),
            (xa, zi(xa)),
        ]
    )
    .close()
    .extrude(W - 2 * T_WALL)
    .translate((0, W - T_WALL, 0))
)

part = body.cut(cav)

# ---- side rails (curbs) on both edges, top parallel to the slope ----
rail_prof = [(0.0, 0.0), (L, H), (L, H + RAIL_H), (0.0, RAIL_H)]
rail1 = (
    cq.Workplane("XZ")
    .polyline(rail_prof)
    .close()
    .extrude(RAIL_W)
    .translate((0, RAIL_W, 0))
)
part = part.union(rail1).union(rail1.translate((0, W - RAIL_W, 0)))

# ---- transverse grip cleats on the walking surface, between the rails ----
for i in range(6):
    xc = 40.0 + i * 33.0
    prof = [
        (xc, sz(xc)),
        (xc + GW, sz(xc + GW)),
        (xc + GW, sz(xc + GW) + GH),
        (xc, sz(xc) + GH),
    ]
    cleat = (
        cq.Workplane("XZ")
        .polyline(prof)
        .close()
        .extrude(W - 2 * RAIL_W)
        .translate((0, W - RAIL_W, 0))
    )
    part = part.union(cleat)

# ---- trim the fragile knife tip at the foot: leave a solid vertical front face ----
keep = (
    cq.Workplane("XY")
    .box(L, W, H + 60)
    .translate((8.0 + L / 2.0, W / 2.0, (H + 60) / 2.0 - 30.0))
)
part = part.intersect(keep)

result = part
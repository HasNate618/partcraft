import cadquery as cq
from math import tan, radians

t = tan(radians(12.0))
BASE_H = 8.0
W, D = 140.0, 100.0


def fy(z, y0, z0=8.0):
    """y of a plane tilted 12 deg back (top toward -Y), passing (y0,z0)."""
    return y0 - t * (z - z0)


# ---------------- base plate ----------------
res = (cq.Workplane("XY")
       .box(W, D, BASE_H, centered=(True, True, False))
       .translate((0.0, 3.0, 0.0))
       .edges("|Z").fillet(16.0))

# ---------------- tall rear backrest (lid leans on it) ----------------
ZT = 175.0
THK = 14.3           # y-offset of a 14 mm thick plate
yb_top_f = fy(ZT, 16.0)
yb_bot_f = fy(2.0, 16.0)
back_pts = [(yb_bot_f, 2.0),
            (yb_top_f, ZT),
            (yb_top_f - THK, ZT),
            (yb_bot_b := yb_bot_f - THK, 2.0)]
back = (cq.Workplane("YZ")
        .polyline(back_pts).close()
        .extrude(120.0)
        .translate((-60.0, 0.0, 0.0)))

# ---------------- front lip: makes the capture slot ----------------
ZL = 70.0
LT = 10.2
yl_top_r = fy(ZL, 28.0)
yl_bot_r = fy(2.0, 28.0)
lip_pts = [(yl_bot_r, 2.0),
           (yl_top_r, ZL),
           (yl_top_r + LT, ZL),
           (yl_bot_r + LT, 2.0)]
lip = (cq.Workplane("YZ")
       .polyline(lip_pts).close()
       .extrude(120.0)
       .translate((-60.0, 0.0, 0.0)))

res = res.union(back).union(lip)

# ---------------- soften the exposed top edges ----------------
try:
    tops = res.edges(cq.selectors.BoxSelector((-100, -100, ZT - 6), (100, 100, ZT + 6)))
    res = res.fillet(4.0, tops)
except Exception:
    pass

try:
    ltops = res.edges(cq.selectors.BoxSelector((-100, -100, ZL - 5), (100, 100, ZL + 5)))
    res = res.fillet(3.0, ltops)
except Exception:
    pass

# ---------------- fillet plate-to-base junctions for strength ----------------
try:
    j = res.edges(cq.selectors.BoxSelector((-62, -60, 7.6), (62, 55, 8.4)))
    res = res.fillet(3.0, j)
except Exception:
    pass

result = res
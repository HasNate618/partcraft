import cadquery as cq
from math import cos, sin, radians

W = 30.0          # width of the strap (extrusion direction, = Z in print orientation)
T = 6.0           # strap thickness

# ---------------- tab handle (60 deg, 15 mm long, rounded tip) ----------------
ang = radians(60)
d = (cos(ang), sin(ang))          # tab axis direction
n = (-sin(ang), cos(ang))         # tab transverse direction
B = (109.5, 3.0)                  # centre of tab root on strap end
h = T / 2.0

top_base = (B[0] + h * n[0], B[1] + h * n[1])
bot_base = (B[0] - h * n[0], B[1] - h * n[1])

TAB = 15.0
top_end = (top_base[0] + TAB * d[0], top_base[1] + TAB * d[1])
bot_end = (bot_base[0] + TAB * d[0], bot_base[1] + TAB * d[1])
tip_c   = (B[0] + TAB * d[0], B[1] + TAB * d[1])
tip_mid = (tip_c[0] + h * d[0], tip_c[1] + h * d[1])

# where tab faces meet the strap faces (y = T and y = 0)
t = (T - top_base[1]) / d[1]
p_top = (top_base[0] + t * d[0], T)
t = (0.0 - bot_base[1]) / d[1]
p_bot = (bot_base[0] + t * d[0], 0.0)

# ---------------- hook outer corner arc (R6) ----------------
oc_r = 6.0
oc_mid = (6.0 - oc_r * cos(radians(45)), -13.0 - oc_r * sin(radians(45)))

# ---------------- side profile ----------------
prof = (cq.Workplane("XY")
        .moveTo(0, 6)
        # top edge of strap with 3 flex grooves (cut down to 3.5)
        .lineTo(28.5, 6).lineTo(28.5, 3.5).lineTo(31.5, 3.5).lineTo(31.5, 6)
        .lineTo(58.5, 6).lineTo(58.5, 3.5).lineTo(61.5, 3.5).lineTo(61.5, 6)
        .lineTo(88.5, 6).lineTo(88.5, 3.5).lineTo(91.5, 3.5).lineTo(91.5, 6)
        # tab top face and rounded tip
        .lineTo(p_top[0], p_top[1])
        .lineTo(top_end[0], top_end[1])
        .threePointArc((tip_mid[0], tip_mid[1]), (bot_end[0], bot_end[1]))
        .lineTo(p_bot[0], p_bot[1])
        # bottom edge of strap with 2 opposing flex grooves (cut up to 2.5)
        .lineTo(76.5, 0).lineTo(76.5, 2.5).lineTo(73.5, 2.5).lineTo(73.5, 0)
        .lineTo(46.5, 0).lineTo(46.5, 2.5).lineTo(43.5, 2.5).lineTo(43.5, 0)
        # hook inner throat
        .lineTo(6, 0)
        .lineTo(6, -13)
        .lineTo(15, -13)
        # rounded hook tip
        .threePointArc((18, -16), (15, -19))
        .lineTo(6, -19)
        # rounded outer bottom corner
        .threePointArc((oc_mid[0], oc_mid[1]), (0, -13))
        .close())

result = prof.extrude(W)
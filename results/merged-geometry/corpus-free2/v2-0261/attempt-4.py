import cadquery as cq

L, W, H = 300.0, 200.0, 25.0
WALL, FLOOR = 2.0, 2.0
R_OUT, RIM_W, LIP = 15.0, 10.0, 1.5

# 10 mm flat rim at the top -> cavity 280 x 180; 2 mm wall below the rim,
# so the outer skin flares out 8 mm over 13 mm of height (no overhang > 45 deg)
FLARE_OFF = RIM_W - WALL                              # 8.0
BODY_W, BODY_D = L - 2*FLARE_OFF, W - 2*FLARE_OFF     # 284 x 184
R_BODY = R_OUT - FLARE_OFF                            # 7.0
Z_FLARE = 12.0


def rrect(w, d, r, z):
    """Rounded-rectangle closed wire on a plane at height z."""
    x, y = w/2.0, d/2.0
    k = r*(1.0 - 0.7071067811865476)
    return (cq.Workplane("XY").workplane(offset=z)
            .moveTo(-x + r, -y)
            .lineTo(x - r, -y)
            .threePointArc((x - k, -y + k), (x, -y + r))
            .lineTo(x, y - r)
            .threePointArc((x - k, y - k), (x - r, y))
            .lineTo(-x + r, y)
            .threePointArc((-x + k, y - k), (-x, y - r))
            .lineTo(-x, -y + r)
            .threePointArc((-x + k, -y + k), (-x + r, -y))
            .close())


# ---------------- outer shell -------------------------------
body = rrect(BODY_W, BODY_D, R_BODY, 0.0).extrude(Z_FLARE)

Z_FLARE_TOP = H - LIP                                 # 23.5 - vertical band so the OD stays 300 x 200
w1 = rrect(BODY_W, BODY_D, R_BODY, Z_FLARE).wire().val()
w2 = rrect(L, W, R_OUT, Z_FLARE_TOP).wire().val()
flare = cq.Workplane("XY").add(cq.Solid.makeLoft([w1, w2]))
cap = rrect(L, W, R_OUT, Z_FLARE_TOP).extrude(LIP)

tray = body.union(flare).union(cap)

# ---------------- 1.5 mm rounded lip on outer top edge ------
tray = tray.faces(">Z").edges().fillet(LIP)

# ---------------- inner cavity (2 mm walls, 2 mm floor) -----
CAV_W, CAV_D = L - 2*RIM_W, W - 2*RIM_W               # 280 x 180
R_CAV = R_OUT - RIM_W                                 # 5.0
cavity = rrect(CAV_W, CAV_D, R_CAV, FLOOR).extrude(H - FLOOR + 3.0)
tray = tray.cut(cavity)

# ---------------- 40 mm finger notches on short sides -------
NOTCH_W, NOTCH_Z = 40.0, 17.0
notch = (cq.Workplane("XZ")
         .moveTo(L/2 - 22, H + 3)
         .lineTo(L/2 + 5, H + 3)
         .lineTo(L/2 + 5, NOTCH_Z)
         .lineTo(L/2 - 22, NOTCH_Z)
         .close()
         .extrude(NOTCH_W/2, both=True))

tray = tray.cut(notch)
tray = tray.cut(notch.mirror("YZ"))

result = tray
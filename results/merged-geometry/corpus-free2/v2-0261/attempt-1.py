import cadquery as cq

L, W, H = 300.0, 200.0, 25.0
WALL, FLOOR = 2.0, 2.0
R_OUT, RIM_W, LIP = 15.0, 10.0, 1.5

# rim is 10 mm wide flat band at z=25 -> cavity opening 280 x 180
# wall is 2 mm below the rim, so the outer skin flares out 8 mm over 13 mm height
FLARE_OFF = RIM_W - WALL                              # 8.0
BODY_W, BODY_D = L - 2*FLARE_OFF, W - 2*FLARE_OFF     # 284 x 184
R_BODY = R_OUT - FLARE_OFF                            # 7.0
Z_FLARE = 12.0


def rrect_wire(w, d, r, z):
    wp = cq.Workplane("XY").workplane(offset=z).rect(w, d).vertices().fillet(r)
    return wp.wire().val()


# ---------------- outer shell -------------------------------
body = (cq.Workplane("XY")
        .rect(BODY_W, BODY_D).vertices().fillet(R_BODY)
        .extrude(Z_FLARE))

flare = (cq.Workplane("XY")
         .add(rrect_wire(BODY_W, BODY_D, R_BODY, Z_FLARE))
         .add(rrect_wire(L, W, R_OUT, H))
         .loft())

tray = body.union(flare)

# ---------------- 1.5 mm rounded lip on outer top edge ------
tray = tray.faces(">Z").edges().fillet(LIP)

# ---------------- inner cavity (2 mm walls, 2 mm floor) -----
CAV_W, CAV_D = L - 2*RIM_W, W - 2*RIM_W               # 280 x 180
R_CAV = R_OUT - RIM_W                                 # 5.0
cavity = (cq.Workplane("XY").workplane(offset=FLOOR)
          .rect(CAV_W, CAV_D).vertices().fillet(R_CAV)
          .extrude(H - FLOOR + 3))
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
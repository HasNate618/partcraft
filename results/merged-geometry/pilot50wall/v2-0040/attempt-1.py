import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 90.0, 50.0, 25.0      # overall envelope
T = 3.0                          # wall / floor thickness
FOOT_H, FOOT_R = 6.0, 5.0        # feet: 6 mm tall, dia 10
FLOOR_Z = FOOT_H + T             # 9.0 = top of the tray floor
LIP_Z = 15.0                     # front lip height above the bench
SLOT_W = 8.0                     # drainage gap width
SLOT_X = 18.0                    # gap centres (+/- from middle)

# ---------------- outer shell ----------------
body = (cq.Workplane("XY")
        .workplane(offset=FOOT_H)
        .box(L, W, H - FOOT_H, centered=(True, True, False))
        .edges("|Z").fillet(6.0))

# ---------------- inner cavity (3 mm walls, 3 mm floor) ----------------
cavity = (cq.Workplane("XY")
          .workplane(offset=FLOOR_Z)
          .box(L - 2 * T, W - 2 * T, 40.0, centered=(True, True, False))
          .edges("|Z").fillet(3.0))     # keeps the 3 mm wall constant round the corners

body = body.cut(cavity)

# ---------------- sloped rim: 15 mm front lip rising to 25 mm at the back -------
wedge = (cq.Workplane("YZ", origin=(L / 2, 0, 0))
         .polyline([(-W / 2, LIP_Z), (W / 2, H), (W / 2, H + 20), (-W / 2, H + 20)])
         .close()
         .extrude(-L))
body = body.cut(wedge)

# ---------------- two 8 mm drainage gaps through the floor ----------------
for sx in (-1, 1):
    slot = (cq.Workplane("XY")
            .workplane(offset=FOOT_H - 1.0)
            .center(sx * SLOT_X, 0)
            .box(SLOT_W, W - 2 * T - 1.0, T + 2.0, centered=(True, True, False)))
    body = body.cut(slot)

# ---------------- four corner feet ----------------
for sx in (-1, 1):
    for sy in (-1, 1):
        foot = (cq.Workplane("XY")
                .center(sx * (L / 2 - 8.0), sy * (W / 2 - 8.0))
                .circle(FOOT_R)
                .extrude(FOOT_H))
        body = body.union(foot)

result = body
import cadquery as cq
from cadquery.selectors import BoxSelector

W, D, H = 400.0, 250.0, 80.0
PLATE, WALL_T, R = 5.0, 20.0, 3.0
CUBBY_W, CUBBY_H, DIV = 60.0, 40.0, 6.0
PITCH = CUBBY_W + DIV          # 66
CZ = 40.0                      # cubby vertical centre
YS = (-PITCH, 0.0, PITCH)

# 1. solid shell, 3 mm fillets on the outer edges
body = cq.Workplane("XY").box(W, D, H).translate((0, 0, H / 2))
body = body.edges("|Z").fillet(R)
body = body.faces(">Z").edges().fillet(R)
body = body.faces("<Z").edges().fillet(R)

# 2. hollow the underside: leaves a 5 mm top plate over two 20 mm solid side walls
cavity = (cq.Workplane("XY")
          .box(W - 2 * WALL_T, D + 20, H - PLATE)
          .translate((0, 0, (H - PLATE) / 2)))
body = body.cut(cavity)

# 3. round the inside vertical corners of the two walls
body = body.edges("|Z").fillet(R)

# 4. three 60 x 40 cubbies through each side wall, 6 mm vertical dividers
for sx in (-1.0, 1.0):
    for yc in YS:
        slot = (cq.Workplane("XY")
                .box(WALL_T + 10, CUBBY_W, CUBBY_H)
                .translate((sx * (W / 2 - WALL_T / 2), yc, CZ)))
        body = body.cut(slot)

# 5. 2.5 mm fillets around every cubby opening (6 mm webs leave no room for r3)
for sx in (-1.0, 1.0):
    xa, xb = sorted((sx * (W / 2 - WALL_T) - 1.0, sx * (W / 2) + 1.0))
    for yc in YS:
        sel = BoxSelector((xa, yc - CUBBY_W / 2 - 1.0, CZ - CUBBY_H / 2 - 1.0),
                          (xb, yc + CUBBY_W / 2 + 1.0, CZ + CUBBY_H / 2 + 1.0))
        body = body.edges(sel).fillet(2.5)

result = body
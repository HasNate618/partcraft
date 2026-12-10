import cadquery as cq

# ---- overall envelope ----
W, D, H = 520.0, 240.0, 110.0      # width, depth, overall height

# ---- panel sizes / placement ----
SIDE_T = 7.0        # side panel thickness -> (520 - 6 - 2*250)/2 = 7
TOP_T = 6.0
DIV_T = 6.0
SHELF_T = 5.0
SIDE_H = H - TOP_T            # 104 mm tall sides, top sits on them
SHELF_BOTTOM = 40.0           # shelf underside 40 mm above the desk
SHELF_SETBACK = 10.0          # shelf set back front and back
R = 4.0

def slab(dx, dy, dz, cx, cy, cz):
    return cq.Workplane("XY").box(dx, dy, dz).translate((cx, cy, cz))

left    = slab(SIDE_T, D, SIDE_H, -(W - SIDE_T) / 2.0, 0, SIDE_H / 2.0)
right   = slab(SIDE_T, D, SIDE_H,  (W - SIDE_T) / 2.0, 0, SIDE_H / 2.0)
divider = slab(DIV_T, D, SIDE_H, 0, 0, SIDE_H / 2.0)
top     = slab(W, D, TOP_T, 0, 0, SIDE_H + TOP_T / 2.0)
shelf   = slab(W - 2 * SIDE_T, D - 2 * SHELF_SETBACK, SHELF_T,
               0, 0, SHELF_BOTTOM + SHELF_T / 2.0)

frame = left.union(right).union(divider).union(top).union(shelf).clean()
solid = frame.val()

# ---- 4 mm fillets: four outer vertical corners + top perimeter ----
sel = []
for e in solid.Edges():
    c = e.Center()
    vertical_corner = (abs(abs(c.x) - W / 2.0) < 1e-6 and
                       abs(abs(c.y) - D / 2.0) < 1e-6 and e.Length() > 50)
    top_edge = abs(c.z - H) < 1e-6
    if vertical_corner or top_edge:
        sel.append(e)

solid = solid.fillet(R, sel)
result = cq.Workplane("XY").newObject([solid])
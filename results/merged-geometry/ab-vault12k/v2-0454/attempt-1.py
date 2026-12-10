import cadquery as cq
from cadquery import selectors

W, D, H = 400.0, 250.0, 80.0
T_WALL = 8.0        # side wall thickness
T_PLATE = 5.0       # top plate thickness
T_DIV = 6.0         # vertical divider thickness
CUBBY_W = 60.0      # cubby clear width
CUBBY_H = 40.0      # cubby clear height
SHELF_T = 5.0
SHELF_TOP = 35.0    # cubby floor at z=30..35 -> opening 35..75 = 40 tall
R = 3.0

PLATE_BOT = H - T_PLATE          # 75

# ---- outer shell: solid block, round the 4 vertical corners, carve the underside ----
shell = cq.Workplane("XY").box(W, D, H, centered=False).edges("|Z").fillet(R)

cavity = (cq.Workplane("XY")
          .box(W - 2 * T_WALL, D + 2, PLATE_BOT + 1, centered=False)
          .translate((T_WALL, -1, -1)))
shell = shell.cut(cavity)

# ---- cubby block: three 60 mm bays, 6 mm dividers, mid shelf ----
block_w = 3 * CUBBY_W + 4 * T_DIV      # 204
bx0 = (W - block_w) / 2.0              # 98

body = shell
for i in range(4):
    x0 = bx0 + i * (T_DIV + CUBBY_W)
    body = body.union(cq.Workplane("XY")
                      .box(T_DIV, D, PLATE_BOT + 1, centered=False)
                      .translate((x0, 0, 0)))

body = body.union(cq.Workplane("XY")
                  .box(block_w, D, SHELF_T, centered=False)
                  .translate((bx0, 0, SHELF_TOP - SHELF_T)))

# ---- fillets on the cubby mouths (front / back openings) ----
def safe_fillet(wp, selector, radii):
    for r in radii:
        try:
            return wp.edges(selector).fillet(r)
        except Exception:
            continue
    return wp

# vertical mouth edges (divider ends + inner wall faces) - 6 mm walls, so max ~2.5
body = safe_fillet(body, "|Z", [2.5, 2.0, 1.5])

# horizontal mouth edges at the cubby ceilings / shelf lips
box_sel = selectors.BoxSelector((T_WALL + 1, -1, 25), (W - T_WALL - 1, D + 1, 78))
body = safe_fillet(body, "|X", [3.0, 2.5, 2.0])
# apply the box restriction in a second, explicit attempt
def safe_fillet_sel(wp, s1, s2, radii):
    for r in radii:
        try:
            return wp.edges(s1).edges(s2).fillet(r)
        except Exception:
            continue
    return wp
body = safe_fillet_sel(body, "|X", box_sel, [3.0, 2.5, 2.0])

# ---- round the top perimeter ----
body = safe_fillet(body, ">Z", [3.0, 2.5])

result = body
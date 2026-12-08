import cadquery as cq

# Desk dock: one tray that corrals keys, wallet, sunglasses and phone.
# Outer size 250 x 160 x 25 mm, 3 mm floor and walls.
# Layout (top view, front = y=0):
#   - back strip: 13 mm deep slot along the rear edge -> phone stands upright,
#     leaning on the back wall, held in the slot
#   - front strip: 55 mm deep, full width -> folded sunglasses
#   - middle-left: 120 x 80 mm -> wallet (bifold fits flat)
#   - middle-right: 121 x 80 mm -> keys
L, W, H = 250.0, 160.0, 25.0
floor = 3.0
wall = 3.0

body = cq.Workplane("XY").box(L, W, H, centered=(False, False, False))
body = body.edges("|Z").fillet(8.0)

# pockets as (x0, y0, x1, y1) in plan coordinates
pockets = [
    (wall, W - wall - 13.0, L - wall, W - wall),          # phone slot (back)
    (wall, wall, L - wall, wall + 55.0),                  # sunglasses (front)
    (wall, wall + 58.0, wall + 120.0, wall + 58.0 + 80.0),# wallet
    (wall + 123.0, wall + 58.0, L - wall, wall + 58.0 + 80.0),  # keys
]

for x0, y0, x1, y1 in pockets:
    dx, dy = x1 - x0, y1 - y0
    pocket = (
        cq.Workplane("XY")
        .box(dx, dy, H, centered=(False, False, False))
        .edges("|Z")
        .fillet(4.0)
        .translate((x0, y0, floor))
    )
    body = body.cut(pocket)

result = body
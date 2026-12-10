import cadquery as cq

W = 84.0          # outer width  (X)
D = 85.0          # outer depth  (Y)
T = 5.0           # wall thickness
FLOOR_T = 6.0     # base plate thickness
BACK_H = 92.0     # back wall height
LIP_H = 16.0      # front retaining lip height
SIDE_FRONT_H = 26.0   # side wall height at the front

y_back_o = D / 2.0
y_front_o = -D / 2.0

# --- base plate ---
base = cq.Workplane("XY").box(W, D, FLOOR_T, centered=(True, True, False))

# --- back wall (full width so it fuses with the side walls) ---
back = (cq.Workplane("XY")
        .box(W, T, BACK_H, centered=(True, True, False))
        .translate((0, y_back_o - T / 2.0, 0)))

# --- front lip ---
lip = (cq.Workplane("XY")
       .box(W, T, LIP_H, centered=(True, True, False))
       .translate((0, y_front_o + T / 2.0, 0)))

# --- side walls with a concave swooping top edge ---
def side_wall(sign):
    p = (cq.Workplane("YZ")
         .moveTo(y_front_o, 0)
         .lineTo(y_back_o, 0)
         .lineTo(y_back_o, BACK_H)
         .threePointArc((0.0, 52.0), (y_front_o, SIDE_FRONT_H))
         .close()
         .extrude(T))
    if sign > 0:
        p = p.translate((W / 2.0 - T, 0, 0))
    else:
        p = p.translate((-W / 2.0, 0, 0))
    return p

part = (base
        .union(back)
        .union(lip)
        .union(side_wall(1))
        .union(side_wall(-1)))

# --- decorative / vent holes through the back wall ---
pts = [(x, z) for x in (-22.0, 0.0, 22.0) for z in (46.0, 68.0)]
holes = (cq.Workplane("XZ", origin=(0, 45, 0))
         .pushPoints(pts)
         .circle(5.0)
         .extrude(20.0))
part = part.cut(holes)

# --- soften the four outer vertical corners ---
def is_outer_corner(e):
    c = e.Center()
    return abs(abs(c.x) - W / 2.0) < 0.05 and abs(abs(c.y) - D / 2.0) < 0.05

corners = part.edges("|Z").filter(is_outer_corner)
part = corners.fillet(4.0)

result = part
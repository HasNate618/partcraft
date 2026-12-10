import cadquery as cq

# ---- nominal dimensions (mm) ----
W, D, H = 480.0, 200.0, 75.0     # overall block
TOP_T   = 6.0                    # top plate thickness
WALL    = 5.0                    # side wall thickness
RIB_W   = 50.0                   # rib width
RIB_H   = 60.0                   # rib height
HOLE_D  = 50.0                   # rear cable hole diameter
PAD_D   = 10.0                   # rubber pad recess diameter
PAD_DEP = 3.0                    # rubber pad recess depth
BOSS    = 18.0                   # corner pad boss
R_TOP   = 4.0                    # top edge radius

cav_h = H - TOP_T                # 69  interior height
int_x = W - 2 * WALL             # 470 interior width
int_y = D - 2 * WALL             # 190 interior depth

# ---- outer block ----
result = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))

# ---- hollow underside: 5 mm walls, 6 mm top, open at the bottom ----
cavity = (cq.Workplane("XY")
          .box(int_x, int_y, cav_h + 1.0, centered=(True, True, False))
          .translate((0, 0, -1.0)))
result = result.cut(cavity)

# ---- three stiffening ribs, 50 wide x 60 tall, hung from the top plate ----
# (9 mm clearance above the desk; middle rib stops short of the cable port)
rib_z0 = cav_h - RIB_H
ribs = [(-120.0, 0.0, int_y), (0.0, -30.0, 130.0), (120.0, 0.0, int_y)]
for cx, cy, length in ribs:
    rib = (cq.Workplane("XY")
           .box(RIB_W, length, RIB_H, centered=(True, True, False))
           .translate((cx, cy, rib_z0)))
    result = result.union(rib)

# ---- corner bosses so the pad recesses land on solid material ----
bx = W / 2 - WALL - BOSS / 2
by = D / 2 - WALL - BOSS / 2
corners = [(sx * bx, sy * by) for sx in (-1, 1) for sy in (-1, 1)]
for cx, cy in corners:
    boss = (cq.Workplane("XY")
            .box(BOSS, BOSS, cav_h, centered=(True, True, False))
            .translate((cx, cy, 0.0)))
    result = result.union(boss)

# ---- rubber pad recesses: 10 mm dia x 3 mm deep at each corner ----
for cx, cy in corners:
    pocket = (cq.Workplane("XY").circle(PAD_D / 2)
              .extrude(PAD_DEP + 1.0)
              .translate((cx, cy, -1.0)))
    result = result.cut(pocket)

# ---- 50 mm cable hole through the rear wall ----
port = (cq.Workplane("XY").circle(HOLE_D / 2).extrude(20.0)
        .translate((0, 0, -10.0))
        .rotate((0, 0, 0), (1, 0, 0), 90)
        .translate((0, 100.0, 37.5)))
result = result.cut(port)

# ---- 4 mm radius on the top plate edges ----
result = result.faces(">Z").edges().fillet(R_TOP)
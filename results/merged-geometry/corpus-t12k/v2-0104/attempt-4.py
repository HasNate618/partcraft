import cadquery as cq

# ---------------- parameters (mm) ----------------
BODY_L  = 90.0    # body length  (X)  + 10 tab = 100 overall
W       = 70.0    # width        (Y)
H       = 25.0    # height       (Z)
WALL    = 3.0     # side wall
FLOOR   = 3.0     # floor under the bowl
TAB_L   = 10.0    # hanging tab projection (X)
TAB_W   = 20.0    # hanging tab width (Y)
BOWL_R  = 30.0    # bowl curvature radius
DR_D    = 6.0     # drain hole diameter
DR_OFF  = 11.0    # drain hole offset from bowl centre
HANG_D  = 6.0     # hanging hole diameter
HANG_Z  = 16.0    # hanging hole height

X_FRONT = -50.0
BODY_CX = X_FRONT + BODY_L / 2.0            # -5
TAB_CX  = X_FRONT + BODY_L + TAB_L / 2.0    # 45
Z_BOWL  = FLOOR + BOWL_R                    # sphere centre height = 33
WELL_Z  = 14.0                              # flat ledge level; bowl dips below it

# ---------------- outer body ----------------
body = (cq.Workplane("XY")
        .box(BODY_L, W, H, centered=(True, True, False))
        .translate((BODY_CX, 0, 0)))
body = body.edges("|Z").fillet(10.0)

# ---------------- hanging tab (tang at the back) ----------------
tab = (cq.Workplane("XY")
       .box(TAB_L, TAB_W, H, centered=(True, True, False))
       .translate((TAB_CX, 0, 0)))
tab = tab.edges("|Z").fillet(4.0)

part = body.union(tab)

# ---------------- inner cavity ----------------
cav = (cq.Workplane("XY")
       .box(BODY_L - 2 * WALL, W - 2 * WALL, H, centered=(True, True, False))
       .translate((BODY_CX, 0, WELL_Z)))
cav = cav.edges("|Z").fillet(8.0)
cav = cav.faces("<Z").edges().fillet(3.0)

# curved bowl: 30 mm radius sphere, 22 mm deep (25 tall - 3 floor)
bowl = cq.Workplane("XY").sphere(BOWL_R).translate((BODY_CX, 0, Z_BOWL))

part = part.cut(cav.union(bowl))

# ---------------- four 6 mm drain holes in the bowl ----------------
for sx in (-1, 1):
    for sy in (-1, 1):
        part = part.cut(
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(BODY_CX + sx * DR_OFF, sy * DR_OFF)
            .circle(DR_D / 2.0)
            .extrude(H + 6.0))

# ---------------- hanging hole through the tab ----------------
part = part.cut(
    cq.Workplane("YZ")
    .center(0, HANG_Z)
    .circle(HANG_D / 2.0)
    .extrude(TAB_L + 4.0)
    .translate((TAB_CX - TAB_L / 2.0 - 2.0, 0, 0)))

result = part.edges(">Z").fillet(1.2)
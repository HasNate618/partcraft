import cadquery as cq

# ---------------- parameters (mm) ----------------
TRAY_L    = 130.0          # length along the tub rim
TRAY_W    = 80.0           # width across the rim
WALL      = 5.0
WALL_H    = 22.0           # wall height above tray floor
FLOOR_T   = 8.0            # floor slab thickness
LEG_LEN   = 30.0           # clamp leg drop below floor underside
LEG_T     = 6.0
SLOT_W    = 32.0           # clamp slot width (tub rim nests here)
CHAM_BOT  = 6.0            # bottom outer chamfer (kills the overhang)
CHAM_ROOF = 4.0            # 45 deg chamfer in clamp slot roof
RIDGE_W   = 6.0
RIDGE_H   = 6.0
RIDGE_Y   = (-22.0, 0.0, 22.0)

CAV_L = TRAY_L - 2*WALL
CAV_W = TRAY_W - 2*WALL

z_floor_top = 0.0
z_floor_bot = -FLOOR_T
z_leg_bot   = z_floor_bot - LEG_LEN

# ---------------- tray shell ----------------
body = (cq.Workplane("XY")
        .box(TRAY_L, TRAY_W, FLOOR_T + WALL_H, centered=(True, True, False))
        .translate((0, 0, z_floor_bot)))
body = body.edges("|Z").fillet(8.0)
body = body.edges("<Z").chamfer(CHAM_BOT)

cavity = (cq.Workplane("XY")
          .box(CAV_L, CAV_W, WALL_H + 1.0, centered=(True, True, False))
          .edges("|Z").fillet(8.0)
          .translate((0, 0, -1.0)))
body = body.cut(cavity)

# ---------------- soap rest ridges ----------------
for y in RIDGE_Y:
    ridge = (cq.Workplane("XY")
             .box(CAV_L - 2.0, RIDGE_W, RIDGE_H, centered=(True, True, False))
             .translate((0, y, z_floor_top)))
    body = body.union(ridge)

# ---------------- clamp legs (grip the tub rim) ----------------
for s in (-1, 1):
    leg = (cq.Workplane("XY")
           .box(TRAY_L, LEG_T, LEG_LEN + 1.0, centered=(True, True, False))
           .translate((0, s * (SLOT_W/2.0 + LEG_T/2.0), z_leg_bot)))
    body = body.union(leg)

# ---------------- clamp slot with self-supporting roof ----------------
slot = (cq.Workplane("YZ")
        .moveTo( SLOT_W/2.0, z_leg_bot - 1.0)
        .lineTo( SLOT_W/2.0, -CHAM_ROOF)
        .lineTo( SLOT_W/2.0 - CHAM_ROOF, z_floor_bot)
        .lineTo(-(SLOT_W/2.0 - CHAM_ROOF), z_floor_bot)
        .lineTo(-SLOT_W/2.0, -CHAM_ROOF)
        .lineTo(-SLOT_W/2.0, z_leg_bot - 1.0)
        .close()
        .extrude(TRAY_L/2.0 + 1.0, both=True))
body = body.cut(slot)

# ---------------- drainage slots ----------------
for x in (-48.0, -24.0, 0.0, 24.0, 48.0):
    for y in (-11.0, 11.0):
        d = (cq.Workplane("XY")
             .box(14.0, 5.0, 13.0, centered=(True, True, False))
             .translate((x, y, z_floor_bot - 4.0)))
        body = body.cut(d)

result = body
import cadquery as cq

# ---------------- parameters (mm) ----------------
TRAY_L, TRAY_W = 130.0, 80.0     # tray footprint (X = along rim, Y = across rim)
WALL, WALL_H   = 5.0, 22.0       # wall thickness / height above floor
FLOOR_T        = 8.0             # floor slab thickness
LEG_LEN, LEG_T = 30.0, 6.0       # clamp legs
SLOT_W         = 32.0            # clamp slot (tub rim nests here)
CHAM_ROOF      = 4.0             # 45 deg self-supporting slot roof
RIDGE_W, RIDGE_H = 6.0, 6.0
RIDGE_Y        = (-22.0, 0.0, 22.0)
CAV_L, CAV_W   = TRAY_L - 2*WALL, TRAY_W - 2*WALL

z_fb = -FLOOR_T                  # tray floor underside
z_lb = z_fb - LEG_LEN            # leg bottom

# ---------------- tray shell ----------------
shell = (cq.Workplane("XY")
         .box(TRAY_L, TRAY_W, FLOOR_T + WALL_H, centered=(True, True, False))
         .translate((0, 0, z_fb))
         .edges("|Z").fillet(8.0))
cavity = (cq.Workplane("XY")
          .box(CAV_L, CAV_W, WALL_H, centered=(True, True, False))
          .edges("|Z").fillet(8.0)
          .translate((0, 0, 0.0)))
shell = shell.cut(cavity)

# ---------------- solid pieces to fuse ----------------
parts = [shell.val()]
for y in RIDGE_Y:
    parts.append(cq.Workplane("XY")
                 .box(CAV_L - 2.0, RIDGE_W, RIDGE_H + 1.0, centered=(True, True, False))
                 .translate((0, y, -1.0)).val())
for s in (-1, 1):
    parts.append(cq.Workplane("XY")
                 .box(TRAY_L, LEG_T, LEG_LEN + 1.5, centered=(True, True, False))
                 .translate((0, s*(SLOT_W/2.0 + LEG_T/2.0), z_lb)).val())

solid = parts[0]
for p in parts[1:]:
    solid = solid.fuse(p)

# ---------------- cutters: clamp slot + drains ----------------
half = SLOT_W/2.0 + 0.05
slot = (cq.Workplane("YZ")
        .moveTo( half, z_lb - 1.0)
        .lineTo( half, -CHAM_ROOF)
        .lineTo( half - CHAM_ROOF, z_fb)
        .lineTo(-(half - CHAM_ROOF), z_fb)
        .lineTo(-half, -CHAM_ROOF)
        .lineTo(-half, z_lb - 1.0)
        .close()
        .extrude(TRAY_L/2.0 + 2.0, both=True))
cutters = [slot.val()]
for x in (-48.0, -24.0, 0.0, 24.0, 48.0):
    for y in (-11.0, 11.0):
        cutters.append(cq.Workplane("XY")
                       .box(14.0, 5.0, 13.0, centered=(True, True, False))
                       .translate((x, y, z_fb - 4.0)).val())

cutter = cutters[0]
for c in cutters[1:]:
    cutter = cutter.fuse(c)

solid = solid.cut(cutter)

# soften the top rim of the tray
solid = cq.Workplane(obj=solid).edges(">Z").fillet(2.0).val()

result = cq.Workplane(obj=solid)
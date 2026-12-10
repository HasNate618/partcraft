import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H, PLATE_T = 50.0, 80.0, 4.0
WALL       = 3.0
HOOK_W     = 44.0
HOOK_REACH = 40.0     # forward from plate front face
ARM_Z      = 32.0     # hook arm underside height
ARM_T      = 8.0      # arm thickness
LIP_T      = 6.0      # lip thickness (Y)
LIP_RISE   = 6.0      # lip rise above arm top
TRAY_D     = 30.0     # tray depth forward from plate face
TRAY_H     = 15.0     # tray overall wall height
TRAY_FL    = 3.0      # tray floor thickness
SLOT_W, SLOT_L, SLOT_PITCH = 4.0, 14.0, 9.0
HOLE_D, HOLE_X, HOLE_Z = 4.0, 15.0, 68.0
CB_D, CB_DEPTH = 8.0, 2.0

# ---------------- backplate ----------------
plate = cq.Workplane("XY").box(PLATE_W, PLATE_T, PLATE_H,
                               centered=(True, False, False))

# ---------------- hook ----------------
# J profile drawn on YZ plane: local x -> global Y (forward), local y -> global Z
prof_pts = [
    (0.0, ARM_Z),                       # underside at plate
    (HOOK_REACH, ARM_Z),                # underside at tip
    (HOOK_REACH, ARM_Z + ARM_T + LIP_RISE),   # front face top
    (HOOK_REACH - LIP_T, ARM_Z + ARM_T + LIP_RISE),  # lip top back
    (HOOK_REACH - LIP_T, ARM_Z + ARM_T),      # lip inner (re-entrant)
    (0.0, ARM_Z + ARM_T),                     # arm top back to plate
]
hook = (
    cq.Workplane("YZ")
    .polyline(prof_pts)
    .close()
    .extrude(HOOK_W / 2, both=True)
)
# round the front top/bottom corners generously
hook = hook.edges("|X").edges(
    cq.selectors.BoxSelector((-100, HOOK_REACH - 0.5, 0), (100, HOOK_REACH + 0.5, 200))
).fillet(3.0)
# round the lip corners
hook = hook.edges("|X").edges(
    cq.selectors.BoxSelector((-100, HOOK_REACH - LIP_T - 0.5, 0),
                             (100, HOOK_REACH - LIP_T + 0.5, 200))
).fillet(1.5)
hook = hook.translate((0, PLATE_T, 0))

# ---------------- drain tray ----------------
tray_outer = (
    cq.Workplane("XY")
    .box(PLATE_W, TRAY_D, TRAY_H, centered=(True, False, False))
    .translate((0, PLATE_T, 0))
)
# open-top pocket: 3 mm side + front walls, floor 3 mm, open at the plate face
cavity = (
    cq.Workplane("XY")
    .box(PLATE_W - 2 * WALL, TRAY_D - WALL, TRAY_H + 5,
         centered=(True, False, False))
    .translate((0, PLATE_T, TRAY_FL))
)
tray = tray_outer.cut(cavity)

# four 4 mm drainage slots through the floor
slot_y = PLATE_T + WALL + SLOT_L / 2 + 2.0
slots = None
for i in range(4):
    x = (i - 1.5) * SLOT_PITCH
    s = (
        cq.Workplane("XY")
        .box(SLOT_W, SLOT_L, TRAY_FL + 2, centered=(True, True, True))
        .translate((x, slot_y, TRAY_FL / 2))
    )
    slots = s if slots is None else slots.union(s)
tray = tray.cut(slots)
# round the two front vertical corners of the tray
tray = tray.edges("|Z").edges(
    cq.selectors.BoxSelector((-100, PLATE_T + TRAY_D - 1, -1),
                             (100, PLATE_T + TRAY_D + 1, TRAY_H + 1))
).fillet(5.0)

# ---------------- mounting holes + counterbores ----------------
cutters = []
for sx in (-HOLE_X, HOLE_X):
    cutters.append(
        cq.Solid.makeCylinder(HOLE_D / 2, PLATE_T + 4,
                              cq.Vector(sx, -2, HOLE_Z), cq.Vector(0, 1, 0))
    )
    cutters.append(
        cq.Solid.makeCylinder(CB_D / 2, CB_DEPTH + 0.5,
                              cq.Vector(sx, PLATE_T - CB_DEPTH + 0.25, HOLE_Z),
                              cq.Vector(0, 1, 0))
    )

result = plate.union(hook).union(tray)
for c in cutters:
    result = result.cut(cq.Workplane("XY").add(c))

# soften the tray rim
result = result.edges(cq.selectors.BoxSelector(
    (-100, -100, TRAY_H - 0.2), (100, 100, TRAY_H + 0.2))).fillet(1.0)

result = result.clean()
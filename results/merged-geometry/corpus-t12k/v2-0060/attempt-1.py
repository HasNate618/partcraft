import cadquery as cq

# ---------------- parameters ----------------
PLATE_W = 50.0      # width  (X)
PLATE_H = 80.0      # height (Z)
PLATE_T = 4.0       # backplate thickness (Y)
WALL    = 3.0       # wall thickness
HOOK_L  = 40.0      # hook forward reach (Y)
TRAY_D  = 30.0      # tray depth (Y)
TRAY_H  = 14.0      # tray wall height (Z)
SLOT_W  = 4.0       # drainage slot width (X)
SLOT_PITCH = 9.0    # slot pitch (X)
HOLE_D  = 4.0       # mounting hole dia
HOLE_X  = 15.0      # hole offset from centre
HOLE_Z  = 68.0      # hole height on plate
FILLET  = 1.5

# ---------------- backplate ----------------
# sits on XZ plane, back face on y=0, extends forward in +Y
plate = (
    cq.Workplane("XZ", origin=(0, 0, 0))
    .box(PLATE_W, PLATE_H, PLATE_T, centered=(True, True, False))
    .translate((0, 0, PLATE_H / 2))
)
# box on XZ plane: local X->X, local Y->+Z ... verify orientation by extruding instead
plate = cq.Workplane("XY").box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, True))
plate = plate.translate((0, 0, PLATE_H / 2))
# now: X = width, Y from 0..PLATE_T (forward thickness), Z 0..PLATE_H

# ---------------- hook ----------------
# arm goes forward from plate top-ish, then curls up/forward
HOOK_Z = 40.0
arm = cq.Workplane("XY").box(PLATE_W - 2 * 0, HOOK_L, 8.0, centered=(True, False, True))
arm = arm.translate((0, PLATE_T, HOOK_Z))
# round the leading underside of the arm with a fillet later; taper front end down
# front lip: a rounded tip rising up
tip = (
    cq.Workplane("XZ")
    .workplane(offset=0)
)
# Build hook profile as a swept/lofted 2D profile in YZ, extruded along X
hook_profile = (
    cq.Workplane("YZ")
    .moveTo(0, HOOK_Z - 4)          # at plate face, lower edge of arm
    .lineTo(HOOK_L, HOOK_Z - 4)     # forward along underside
    .lineTo(HOOK_L, HOOK_Z + 4)     # tip front face
    .lineTo(0, HOOK_Z + 4)          # back along top
    .close()
)
hook = hook_profile.extrude(PLATE_W / 2, both=True)
hook = hook.translate((0, PLATE_T, 0))

# ---------------- tray ----------------
# tray hangs below hook, forward from plate, 30 mm deep, 14 mm wall height
TRAY_Z0 = 6.0                    # tray floor bottom height
TRAY_FLOOR = cq.Workplane("XY").box(PLATE_W, TRAY_D, WALL, centered=(True, False, True))
TRAY_FLOOR = TRAY_FLOOR.translate((0, PLATE_T, TRAY_Z0 + WALL / 2))

# tray outer walls (two sides + front), height TRAY_H above floor bottom
tray_outer = cq.Workplane("XY").box(PLATE_W, TRAY_D, TRAY_H, centered=(True, False, True))
tray_outer = tray_outer.translate((0, PLATE_T, TRAY_Z0 + TRAY_H / 2))

# cavity: inset by WALL on sides and front, open top, floor at TRAY_Z0+WALL
cav_w = PLATE_W - 2 * WALL
cav_d = TRAY_D - WALL
cav_h = TRAY_H - WALL + 2.0     # goes above top so it cuts through
cav = cq.Workplane("XY").box(cav_w, cav_d, cav_h, centered=(True, False, True))
cav = cav.translate((0, PLATE_T + WALL, TRAY_Z0 + WALL + cav_h / 2))

tray = tray_outer.cut(cav)

# drainage slots through the floor
slots = None
n = 4
for i in range(n):
    x = (i - (n - 1) / 2.0) * SLOT_PITCH
    s = cq.Workplane("XY").box(SLOT_W, 12.0, WALL + 2, centered=(True, True, True))
    s = s.translate((x, PLATE_T + WALL + 10.0, TRAY_Z0 + WALL / 2))
    slots = s if slots is None else slots.union(s)
tray = tray.cut(slots)

# ---------------- mounting holes ----------------
holes = (
    cq.Workplane("XY")
    .pushPoints([(-HOLE_X, 0), (HOLE_X, 0)])
    .circle(HOLE_D / 2)
    .extrude(PLATE_T + 2, both=False)
    .translate((0, -1, HOLE_Z))
)

result = plate.union(hook).union(tray).cut(holes).clean()

# fillets
try:
    result = result.edges("|X").fillet(0.8)
except Exception:
    pass
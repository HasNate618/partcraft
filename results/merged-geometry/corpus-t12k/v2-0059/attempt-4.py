import cadquery as cq

# ---------------- parameters (mm) ----------------
EDGE_T   = 20.0   # max thickness of the edge / door it hooks over
ARM_T    = 6.0    # hanging arm = cup back wall thickness
HOOK_W   = 50.0   # hook width (X)
BRIDGE_T = 6.0    # vertical thickness of the bridge (slot roof at Z=0)
REAR_LEN = 50.0   # how far the rear leg reaches down
REAR_T   = 6.0    # rear leg thickness (Y)
CHAM     = 6.0    # 45 deg chamfers on the slot roof -> only 8 mm flat bridge

SPONGE_X = 90.0   # sponge footprint
SPONGE_Y = 60.0
CLR      = 3.0    # clearance per side
WALL     = 4.0
FLOOR_T  = 4.0

# derived X
CX = SPONGE_X / 2 + CLR + WALL      # 52 -> cup outer half width
CVX = SPONGE_X / 2 + CLR            # 48 -> cavity half width

# derived Y
Y_CAV0 = ARM_T                      # 6
Y_CAV1 = ARM_T + SPONGE_Y + 2 * CLR # 72
Y_FRONT = Y_CAV1 + WALL             # 76

# derived Z
FLOOR_TOP = -70.0
FLOOR_BOT = FLOOR_TOP - FLOOR_T     # -74
CUP_TOP   = FLOOR_TOP + 24.0        # -46  back / side rim
FRONT_TOP = FLOOR_TOP + 20.0        # -50  lower front lip (easy sponge grab)

def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))

# ---------------- cup / tray ----------------
cup = box(-CX, CX, 0.0, Y_FRONT, FLOOR_BOT, CUP_TOP)
cavity = box(-CVX, CVX, Y_CAV0, Y_CAV1, FLOOR_TOP, CUP_TOP + 5.0)
cup = cup.cut(cavity)
# lower the front wall to a 20 mm lip
cup = cup.cut(box(-CX - 1, CX + 1, Y_CAV1, Y_FRONT + 1, FRONT_TOP, CUP_TOP + 5.0))

# drain slots through the floor
slots = None
for xc in (-40, -24, -8, 8, 24, 40):
    s = box(xc - 4, xc + 4, 10.0, Y_CAV1 - 4.0, FLOOR_BOT - 1, FLOOR_TOP + 1)
    slots = s if slots is None else slots.union(s)
cup = cup.cut(slots)

# ---------------- hanger arm ----------------
arm = box(-HOOK_W / 2, HOOK_W / 2, 0.0, ARM_T, CUP_TOP - 1.0, 0.0)

# ---------------- hook over the edge ----------------
bridge = box(-HOOK_W / 2, HOOK_W / 2, -EDGE_T - REAR_T, ARM_T, 0.0, BRIDGE_T)
rear   = box(-HOOK_W / 2, HOOK_W / 2, -EDGE_T - REAR_T, -EDGE_T, -REAR_LEN, 0.0)

body = cup.union(arm).union(bridge).union(rear)

# slot for the edge: roof chamfered 45 deg both sides, 8 mm flat left
prof = (cq.Workplane("YZ")
        .polyline([(0.0, -REAR_LEN - 5), (0.0, -CHAM),
                   (-CHAM, 0.0), (-EDGE_T + CHAM, 0.0),
                   (-EDGE_T, -CHAM), (-EDGE_T, -REAR_LEN - 5)])
        .close()
        .extrude(HOOK_W + 10)
        .translate((-HOOK_W / 2 - 5, 0, 0)))
body = body.cut(prof)

# ---------------- soften outer corners ----------------
body = body.edges(cq.selectors.BoxSelector(
    (CX - 1.0, -1.0, FLOOR_BOT - 1.0), (CX + 1.0, Y_FRONT + 1.0, CUP_TOP + 1.0))).fillet(8.0)
body = body.edges(cq.selectors.BoxSelector(
    (-CX - 1.0, -1.0, FLOOR_BOT - 1.0), (-CX + 1.0, Y_FRONT + 1.0, CUP_TOP + 1.0))).fillet(8.0)

result = body
import cadquery as cq
import math

# Overall envelope
W = 100.0      # width  (X)
D = 80.0       # depth  (Y)
H = 110.0      # height (Z)

WALL = 4.0
BASE = 8.0

# Wireless charger puck pocket
PUCK_D = 60.0
PUCK_DEPTH = 8.0

# Phone slot
SLOT_W = 13.0          # slot opening width
SLOT_ANGLE = 68.0      # degrees from horizontal
BACK_TILT = 90.0 - SLOT_ANGLE   # 22 deg lean-back from vertical

# ---------------------------------------------------------------
# Body: an upright slab leaning back, sitting on a thick base
# ---------------------------------------------------------------
# Base plate
base = (
    cq.Workplane("XY")
    .box(W, D, BASE, centered=(True, True, False))
)

# Upright back panel: leaning back 22 deg from vertical
panel_thickness = 20.0
panel_h = H - BASE
panel = (
    cq.Workplane("XZ")
    .center(0, 0)
    .rect(W, panel_thickness)
    .extrude(panel_h)
)
# rotate the panel so its top leans backward (+Y) by BACK_TILT
panel = panel.rotate((0, 0, 0), (1, 0, 0), -BACK_TILT)
panel = panel.translate((0, 0, BASE))
body = base.union(panel)

# ---------------------------------------------------------------
# Puck pocket: circular recess in the base, opening upward
# ---------------------------------------------------------------
pocket = (
    cq.Workplane("XY")
    .center(0, -D/2 + 22.0)
    .circle(PUCK_D/2)
    .extrude(PUCK_DEPTH)
)
body = body.cut(pocket)

# ---------------------------------------------------------------
# Phone slot: 13 mm wide channel, leaning back at 68 deg
# ---------------------------------------------------------------
slot_len = 95.0
slot = (
    cq.Workplane("XZ")
    .center(0, 0)
    .rect(SLOT_W, slot_len)
    .extrude(-slot_len)
)
slot = slot.rotate((0, 0, 0), (1, 0, 0), -BACK_TILT)
slot = slot.translate((0, 8.0, 0))
body = body.cut(slot)

# ---------------------------------------------------------------
# Clean up: round outer vertical edges of base, small fillets
# ---------------------------------------------------------------
body = body.edges("|Z").fillet(6.0)

result = body
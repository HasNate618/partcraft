import cadquery as cq

# ----------------------------------------------------------------------
# Desk caddy for SD cards (standing in slots) and USB sticks (lying in cradles)
# All dimensions in mm, printed flat on the base plate.
# ----------------------------------------------------------------------

BASE_X, BASE_Y, BASE_T = 120.0, 60.0, 4.0      # footprint / plate thickness
BLOCK_TOP = 20.0                               # top face of both racks
BLOCK_Y0, BLOCK_Y1 = -25.0, 25.0               # rack depth (Y)
SD_BLOCK_W, USB_BLOCK_W = 46.0, 60.0

# ---------------- base plate (rounded corners) ----------------
base = (
    cq.Workplane("XY")
    .rect(BASE_X, BASE_Y)
    .extrude(BASE_T)
    .edges("|Z")
    .fillet(6.0)
)

# ---------------- SD card rack (left) ----------------
# SD card: 32 x 24 x 2.1 -> slot 2.5 wide, 26 deep, 16 tall (bottom on base)
sd_block = (
    cq.Workplane("XY")
    .workplane(offset=3.0)
    .rect(SD_BLOCK_W, BLOCK_Y1 - BLOCK_Y0)
    .extrude(BLOCK_TOP - 3.0)
    .edges("|Z")
    .fillet(3.0)
    .translate((-32.0, 0.0, 0.0))
)

SLOT_W = 2.5
SLOT_PITCH = 7.0
SLOT_LEN = 26.0
SD_X0 = -55.0 + 4.0                             # first slot edge
for i in range(6):
    x0 = SD_X0 + i * SLOT_PITCH
    cutter = (
        cq.Workplane("XY")
        .box(SLOT_W, SLOT_LEN, 40.0, centered=(True, True, False))
        .translate((x0 + SLOT_W / 2.0, 0.0, BASE_T))
    )
    sd_block = sd_block.cut(cutter)

# ---------------- USB stick rack (right) ----------------
# U-channels 14 wide, 9 deep, open at the front, closed by a 6 mm back wall
usb_block = (
    cq.Workplane("XY")
    .workplane(offset=3.0)
    .rect(USB_BLOCK_W, BLOCK_Y1 - BLOCK_Y0)
    .extrude(BLOCK_TOP - 3.0)
    .edges("|Z")
    .fillet(3.0)
    .translate((25.0, 0.0, 0.0))
)

GROOVE_W = 14.0
GROOVE_FLOOR = 11.0                             # 9 mm deep cradle
GROOVE_BACK = 19.0                              # back wall 6 mm
USB_X0 = -55.0 + 50.0 + 4.0                     # = -1.0
for i in range(3):
    x0 = USB_X0 + i * (GROOVE_W + 5.0)
    cutter = (
        cq.Workplane("XY")
        .box(GROOVE_W, GROOVE_BACK + 30.0, 30.0 - GROOVE_FLOOR,
             centered=(True, True, False))
        .translate((x0 + GROOVE_W / 2.0, (GROOVE_BACK - 30.0) / 2.0, GROOVE_FLOOR))
    )
    usb_block = usb_block.cut(cutter)

# ---------------- assemble ----------------
caddy = base.union(sd_block).union(usb_block).clean()
# soften the rack rims / slot mouths so cards slip in easily
result = caddy.faces(">Z").edges().fillet(0.8)
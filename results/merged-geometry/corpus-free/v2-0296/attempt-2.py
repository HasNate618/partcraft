import cadquery as cq

# ---- overall dimensions -------------------------------------------------
L, W, H = 130.0, 80.0, 30.0     # length (X), width (Y), height (Z)
T = 2.0                         # wall thickness
F = 2.0                         # floor thickness
R_OUT = 6.0                     # outer corner radius
R_IN = R_OUT - T                # inner corner radius

# ---- outer shell --------------------------------------------------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(R_OUT)
)

# hollow it out from the top, leaving floor F and walls T
pocket = (
    cq.Workplane("XY")
    .box(L - 2 * T, W - 2 * T, H - F + 1.0, centered=(True, True, False))
    .translate((0, 0, F))
    .edges("|Z").fillet(R_IN)
)
tray = outer.cut(pocket)

# ---- solid bit-holder block on the +Y side ------------------------------
# block spans y = 10 .. 38  (28 mm deep), leaving a 48 mm open bin on -Y
BLK_Y0, BLK_Y1 = 10.0, W / 2 - T          # 10 .. 38
BLK_W = BLK_Y1 - BLK_Y0
BLK_CY = (BLK_Y0 + BLK_Y1) / 2.0

block = (
    cq.Workplane("XY")
    .box(L - 2 * T, BLK_W, H - F, centered=(True, True, False))
    .translate((0, BLK_CY, F))
)
tray = tray.union(block)

# ---- ten 6 mm wide, 15 mm deep slots at 12 mm pitch ---------------------
SLOT_W = 6.0
SLOT_D = 15.0          # depth measured down from the top face
PITCH = 12.0
N = 10
# slot pockets span y = 12 .. 38 -> 2 mm end wall toward the open bin
SLOT_Y0, SLOT_Y1 = BLK_Y0 + T, BLK_Y1
SLOT_L = SLOT_Y1 - SLOT_Y0
SLOT_CY = (SLOT_Y0 + SLOT_Y1) / 2.0

for i in range(N):
    x = (-(N - 1) / 2.0 + i) * PITCH
    cutter = (
        cq.Workplane("XY")
        .box(SLOT_W, SLOT_L, SLOT_D + 1.0, centered=(True, True, False))
        .translate((x, SLOT_CY, H - SLOT_D))
    )
    tray = tray.cut(cutter)

result = tray
import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W  = 170.0   # width along the wall (X)
PLATE_H  = 110.0   # height up the wall (Z)
PLATE_T  = 8.0     # thickness off the wall (Y)
CORNER_R = 6.0

SCREW_D  = 6.6     # clearance for M6 / 1/4" screws
CSK_D    = 12.0
CSK_A    = 82.0    # countersink included angle
SCREW_X  = 67.0
SCREW_Z  = [38.0, 0.0, -38.0]

ARM_X    = 50.0    # arm centre offset from the middle
ARM_T    = 14.0    # arm thickness (X)
ARM_ROOT = 6.0     # arms start just inside the plate for a clean union
ARM_HH0  = 35.0    # arm half-height at the plate
HOLE_Y   = 127.0   # axle axis distance from the wall
HOLE_D   = 22.0    # bore for a 20 mm axle / pipe
BOSS_R   = 18.0
BOSS_T   = 22.0

# ---------------- wall plate ----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, True))
    .edges("|Y")
    .fillet(CORNER_R)
    .faces(">Y")
    .workplane()
    .pushPoints([(x, z) for x in (-SCREW_X, SCREW_X) for z in SCREW_Z])
    .cskHole(SCREW_D, CSK_D, CSK_A)
)

# ---------------- two forward arms ----------------
arms = None
for sx in (-1.0, 1.0):
    body = (
        cq.Workplane("YZ")
        .polyline([(ARM_ROOT, -ARM_HH0), (ARM_ROOT, ARM_HH0),
                   (HOLE_Y, 12.0), (HOLE_Y, -12.0)])
        .close()
        .extrude(ARM_T)
        .translate((sx * ARM_X - ARM_T / 2.0, 0, 0))
    )
    boss = (
        cq.Workplane("YZ")
        .center(HOLE_Y, 0)
        .circle(BOSS_R)
        .extrude(BOSS_T)
        .translate((sx * ARM_X - BOSS_T / 2.0, 0, 0))
    )
    arm = body.union(boss)
    arms = arm if arms is None else arms.union(arm)

bracket = plate.union(arms)

# ---------------- axle bore through both arms ----------------
axle = (
    cq.Workplane("YZ")
    .center(HOLE_Y, 0)
    .circle(HOLE_D / 2.0)
    .extrude(400.0, both=True)
)
result = bracket.cut(axle)

# ---------------- blend the arm roots into the plate ----------------
root_sel = (
    cq.selectors.BoxSelector((-58.0, 7.0, -36.0), (-42.0, 9.0, 36.0))
    + cq.selectors.BoxSelector((42.0, 7.0, -36.0), (58.0, 9.0, 36.0))
)
result = result.edges(root_sel).fillet(2.5)
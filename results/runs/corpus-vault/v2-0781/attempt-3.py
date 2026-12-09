import cadquery as cq

# ---------------- parameters (mm) ----------------
NECK_W  = 68.0   # clear width of the clamp channel (left-right, X)
NECK_D  = 34.0   # clear depth of the clamp channel (front-back, Y)
WALL    = 8.0    # clamp wall thickness
CLAMP_H = 55.0   # clamp height (Z)

OUT_W = NECK_W + 2 * WALL      # 84
OUT_D = NECK_D + 2 * WALL      # 50
YF    = OUT_D / 2.0            # +25 front face of the clamp
YCH   = NECK_D / 2.0           # +17 inner face of the front wall

ARM_W    = 60.0                # arm width (X)
ARM_L    = 110.0               # reach in front of the clamp front face
ARM_T    = 8.0                 # arm thickness at the tip
ARM_ROOT = 18.0                # arm thickness where it meets the clamp
TAPER_L  = 50.0                # length over which the arm tapers down
LIP_T    = 6.0                 # front retaining lip thickness (Y)
LIP_H    = 12.0                # lip height above the arm top

SCREW_D  = 5.5                 # M5 clearance
SCREW_Z  = (25.0, 46.0)        # clamp screw heights

HOLE_D, CB_D, CB_DEPTH = 4.5, 8.0, 4.0
SHELF_HOLES = [(x, y) for y in (95.0, 120.0) for x in (-22.0, 22.0)]

# ---------------- clamp sleeve ----------------
body = cq.Workplane("XY").box(OUT_W, OUT_D, CLAMP_H, centered=(True, True, False))
body = body.cut(
    cq.Workplane("XY")
    .box(NECK_W, NECK_D, CLAMP_H + 2, centered=(True, True, False))
    .translate((0, 0, -1))
)

# ---------------- cantilever arm (thick at root, thin at tip) ----------------
arm = (
    cq.Workplane("YZ")
    .polyline([(YCH, 0), (YF + ARM_L, 0), (YF + ARM_L, ARM_T),
               (YF + TAPER_L, ARM_T), (YCH, ARM_ROOT)])
    .close()
    .extrude(ARM_W / 2, both=True)
)
body = body.union(arm)

# ---------------- front retaining lip ----------------
lip = (
    cq.Workplane("XY")
    .box(ARM_W, LIP_T, LIP_H + ARM_T, centered=(True, True, False))
    .translate((0, YF + ARM_L - LIP_T / 2.0, 0))
)
body = body.union(lip)

# ---------------- clamp screw holes (through the front wall) ----------------
for z in SCREW_Z:
    body = body.cut(
        cq.Workplane(cq.Plane(origin=(0, 0, z), xDir=(1, 0, 0), normal=(0, 1, 0)))
        .circle(SCREW_D / 2.0)
        .extrude(OUT_D)
    )

# ---------------- shelf fixing holes (counterbored from below) ----------------
for x, y in SHELF_HOLES:
    body = body.cut(
        cq.Workplane("XY", origin=(x, y, -1.0)).circle(HOLE_D / 2.0).extrude(ARM_T + 3.0)
    )
    body = body.cut(
        cq.Workplane("XY", origin=(x, y, -0.5)).circle(CB_D / 2.0).extrude(CB_DEPTH + 0.5)
    )

# ---------------- soften the four outer clamp corners ----------------
body = (
    body.edges("|Z")
    .filter(lambda e: abs(e.Center().x) > NECK_W / 2 + 2 and abs(e.Center().y) > NECK_D / 2 + 2)
    .fillet(5.0)
)

body = body.faces(">Z").edges().fillet(2.0)
body = (
    body.edges()
    .filter(lambda e: abs(e.Center().z - (ARM_T + LIP_H)) < 0.01)
    .fillet(2.0)
)

result = body
import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H, PLATE_T = 64.0, 140.0, 8.0
TUBE_OD, TUBE_ID, TUBE_H = 56.0, 40.0, 140.0
TUBE_Y = 53.0          # tube axis distance out from wall
ARM_HW = 14.0          # arm half width in X
ARM_C = 36.0           # arm centre height (+/-)
ARM_TOP = 12.0         # arm top offset above centre
ARM_FACE = 3.0         # arm bottom offset below centre at tube end (gives 45 deg underside)

# ---------------- back plate ----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, True))
    .edges("|Y").fillet(8.0)
)

# countersunk screw holes, 4 off
xs = [21.0, -21.0]
zs = [48.0, -48.0]
for x in xs:
    for z in zs:
        plate = (
            plate.faces(">Y")
            .workplane(origin=(x, PLATE_T, z))
            .cboreHole(5.2, 10.0, 2.4, depth=PLATE_T)
        )

# ---------------- drop-in tube ----------------
tube = (
    cq.Workplane("XY")
    .workplane(offset=-TUBE_H / 2.0)
    .circle(TUBE_OD / 2.0)
    .circle(TUBE_ID / 2.0)
    .extrude(TUBE_H)
)
# inner seating taper: bore widens 40 -> 46 over the top 8 mm
taper = (
    cq.Workplane("XY")
    .workplane(offset=TUBE_H / 2.0 - 10.0)
    .circle(TUBE_ID / 2.0)
    .workplane(offset=12.0)
    .circle(TUBE_ID / 2.0 + 4.0)
    .loft()
)
tube = tube.cut(taper)
# bottom lip taper (helps you find the hole from underneath / drainage)
tbot = (
    cq.Workplane("XY")
    .workplane(offset=-TUBE_H / 2.0)
    .circle(TUBE_ID / 2.0 + 3.0)
    .workplane(offset=8.0)
    .circle(TUBE_ID / 2.0)
    .loft()
)
tube = tube.cut(tbot)
tube = tube.translate((0, TUBE_Y, 0))

# ---------------- two gusseted arms ----------------
for c in (ARM_C, -ARM_C):
    pts = [
        (6.0, c - 28.0),
        (6.0, c + ARM_TOP),
        (31.0, c + ARM_TOP),
        (31.0, c - ARM_FACE),
    ]
    arm = (
        cq.Workplane("YZ")
        .polyline(pts)
        .close()
        .extrude(ARM_HW, both=True)
    )
    plate = plate.union(arm)

# ---------------- assemble ----------------
result = plate.union(tube)

# tidy edges: chamfer tube mouth rims
result = result.edges(
    cq.NearestToPointSelector((0, TUBE_Y + TUBE_OD / 2.0, TUBE_H / 2.0))
).chamfer(1.0)
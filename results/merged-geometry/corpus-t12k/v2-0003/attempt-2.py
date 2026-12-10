import cadquery as cq

# ---------------- parameters (mm) ----------------
W, H, T = 400.0, 80.0, 6.0      # backplate width / height / thickness
PROJ    = 70.0                  # hook projection from the front face
TUBE_R  = 5.0                   # hook arm radius  (10 mm round bar)
BALL_R  = 7.5                   # 15 mm ball tip
ARM_Y   = 40.0                  # end of the straight arm
BEND_R  = 28.5                  # 90 deg bend radius
TIP_Y   = ARM_Y + BEND_R        # 68.5 -> ball surface at y=76 -> 70 mm projection
HOOK_XS  = (-150.0, -50.0, 50.0, 150.0)
SCREW_XS = (-175.0, 175.0)      # 350 mm apart
HOLE_R, CSK_R = 2.5, 5.0        # 5 mm through hole, 10 mm countersink head

# ---------------- backplate: stadium profile, rounded ends ----------------
plate = (
    cq.Workplane("XZ")
    .slot2D(W, H)
    .extrude(T)
    .translate((0.0, T, 0.0))            # back face y=0, front face y=6
)

# ---------------- one hook (built at x = 0) ----------------
def make_hook():
    # straight arm, embedded 4 mm into the plate
    arm = (
        cq.Workplane("XZ", origin=(0.0, ARM_Y, 0.0))
        .circle(TUBE_R)
        .extrude(ARM_Y - 2.0)            # y = 2 ... 40
    )
    # 90 deg bend: full torus clipped to the quarter y in [40,68.5], z in [0,28.5]
    torus = cq.Solid.makeTorus(
        BEND_R, TUBE_R,
        cq.Vector(0.0, ARM_Y, BEND_R), cq.Vector(1.0, 0.0, 0.0))
    keep = (
        cq.Workplane("XY")
        .box(2.0 * TUBE_R, BEND_R + 7.0, BEND_R + 2.0 * TUBE_R, centered=False)
        .translate((-TUBE_R, ARM_Y, -2.0 * TUBE_R))
    )
    bend = cq.Workplane(obj=torus).intersect(keep)
    # 15 mm ball tip
    ball = cq.Workplane(obj=cq.Solid.makeSphere(
        BALL_R, -90.0, 90.0, 360.0, cq.Vector(0.0, TIP_Y, BEND_R)))
    return arm.union(bend).union(ball)

part = plate
for x in HOOK_XS:
    part = part.union(make_hook().translate((x, 0.0, 0.0)))

# ---------------- countersunk screw holes ----------------
for x in SCREW_XS:
    part = part.cut(cq.Workplane(obj=cq.Solid.makeCylinder(
        HOLE_R, T + 2.0, cq.Vector(x, -1.0, 0.0), cq.Vector(0.0, 1.0, 0.0))))
    part = part.cut(cq.Workplane(obj=cq.Solid.makeCone(
        CSK_R, HOLE_R, 2.5, cq.Vector(x, T, 0.0), cq.Vector(0.0, -1.0, 0.0))))

result = part
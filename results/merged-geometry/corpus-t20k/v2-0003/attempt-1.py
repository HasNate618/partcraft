import cadquery as cq

# ------------------------------------------------------------------ dimensions
PLATE_L   = 400.0          # overall length  (X)
PLATE_H   = 100.0          # height          (Z)
PLATE_T   = 6.0            # thickness       (Y)
R_END     = PLATE_H / 2.0  # 50 mm rounded ends

HOOK_XS   = (-150.0, -50.0, 50.0, 150.0)   # 4 hooks, 100 mm pitch
STEM_R    = 5.0            # 10 mm stem
BALL_R    = 7.5            # 15 mm ball tip
BEND_R    = 22.5
REACH     = 40.0           # straight run before the bend
TIP_Z     = 35.0           # ball centre height above hook root
SINK      = 4.0            # stem buried in the plate

SCREW_X   = 175.0          # 350 mm apart
SCREW_R   = 2.5            # 5 mm clearance hole
CSK_R     = 5.0            # 10 mm countersink head, 90 deg
SCREW_Z   = 30.0

D = 0.7071067811865476


def solid_wp(s):
    return cq.Workplane("XY").add(s)


# ------------------------------------------------------- backplate (stadium)
plate = cq.Workplane("XY").box(PLATE_L - PLATE_H, PLATE_H, PLATE_T,
                               centered=(True, True, False))
for sx in (-1, 1):
    plate = plate.union(
        cq.Workplane("XY")
        .center(sx * (PLATE_L / 2 - R_END), 0)
        .circle(R_END)
        .extrude(PLATE_T)
    )

# countersunk screw holes, cut while the plate is still lying flat (z = 0..6)
for sx in (-1, 1):
    x = sx * SCREW_X
    plate = plate.cut(
        cq.Workplane("XY").center(x, -SCREW_Z).circle(SCREW_R).extrude(12.0)
    )
    csk = cq.Solid.makeCone(SCREW_R, 6.0, 3.5,
                            cq.Vector(x, -SCREW_Z, 3.5), cq.Vector(0, 0, 1))
    plate = plate.cut(solid_wp(csk))

# stand the plate up: (x,y,z) -> (x, z, -y), front face on y = 0
plate = plate.rotate((0, 0, 0), (1, 0, 0), -90).translate((0, -PLATE_T, 0))


# --------------------------------------------------------------- coat hook
def make_hook():
    path = (
        cq.Workplane("YZ")
        .moveTo(-SINK, 0)
        .lineTo(REACH, 0)
        .threePointArc((REACH + BEND_R * D, BEND_R - BEND_R * D),
                       (REACH + BEND_R, BEND_R))
        .lineTo(REACH + BEND_R, TIP_Z)
    )
    profile = cq.Workplane(
        cq.Plane(origin=cq.Vector(0, -SINK, 0),
                 xDir=cq.Vector(1, 0, 0),
                 normal=cq.Vector(0, 1, 0))
    ).circle(STEM_R)
    stem = profile.sweep(path.wire())
    ball = (cq.Workplane("XY").sphere(BALL_R)
            .translate((0, REACH + BEND_R, TIP_Z)))
    return stem.union(ball)


result = plate
for x in HOOK_XS:
    result = result.union(make_hook().translate((x, 0, 0)))
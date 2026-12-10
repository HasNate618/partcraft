import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W  = 44.0     # plate width  (X)
PLATE_H  = 66.0     # plate height (Z)
PLATE_T  = 8.0      # plate thickness off the wall (Y)
SCREW_Z  = 22.0     # screw spacing above / below centre
SCREW_D  = 5.0      # clearance hole for 4 mm screw
CSK_D    = 10.0     # countersink dia for a flat-head screw

ARM_R    = 8.0      # hook arm radius -> 16 mm dia
Y_START  = 2.0      # start of arm sweep (buried inside the plate)
REACH    = 40.0     # straight run, from the wall face
BEND_R   = 22.0     # bend radius of the upturn
TOP_Y    = REACH + BEND_R
RISE_Z   = 46.0     # top of the upright section
BALL_R   = 10.5     # rounded tip so the robe cannot tear


def xz_plane(y0):
    """Plane at y = y0 whose normal points -Y (back toward the wall)."""
    return cq.Plane(origin=(0.0, y0, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))


def yz_plane(y0):
    """Plane at x = 0 with local x -> +Y and local y -> +Z."""
    return cq.Plane(origin=(0.0, y0, 0.0), xDir=(0.0, 1.0, 0.0), normal=(1.0, 0.0, 0.0))


# ---------------- wall plate ----------------
plate = (
    cq.Workplane(xz_plane(PLATE_T))
    .rect(PLATE_W, PLATE_H)
    .extrude(PLATE_T)          # occupies Y = 0 .. 8
    .edges("|Y").fillet(8.0)
    .faces(">Y").edges().fillet(1.5)
)

# ---------------- hook arm (swept round bar) ----------------
profile = cq.Workplane(xz_plane(-Y_START)).circle(ARM_R)   # normal -Y, so flip below

# profile plane must face +Y at the start of the path
profile = cq.Workplane(
    cq.Plane(origin=(0.0, Y_START, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, 1.0, 0.0))
).circle(ARM_R)

# 45 degree point on the bend, radius 22, centre at (REACH, BEND_R)
bx = REACH + BEND_R * 0.7071067811865476
bz = BEND_R - BEND_R * 0.7071067811865476

path = (
    cq.Workplane(yz_plane(0.0))
    .moveTo(Y_START, 0.0)
    .lineTo(REACH, 0.0)
    .threePointArc((bx, bz), (TOP_Y, BEND_R))
    .lineTo(TOP_Y, RISE_Z)
)

arm = profile.sweep(path.wire(), makeSolid=True)

# rounded tip
tip = cq.Workplane(cq.Plane(origin=TOP_Y and (0.0, TOP_Y, RISE_Z),
                            xDir=(1.0, 0.0, 0.0), normal=(0.0, 0.0, 1.0))).sphere(BALL_R)

# ---------------- screw holes + countersinks ----------------
pts = [(0.0, SCREW_Z), (0.0, -SCREW_Z)]

bore = (
    cq.Workplane(xz_plane(PLATE_T))
    .pushPoints(pts)
    .circle(SCREW_D / 2.0)
    .extrude(PLATE_T + 4.0)     # 8 -> -4 in Y
)

cones = []
for _, gz in pts:
    cones.append(
        cq.Solid.makeCone(
            CSK_D / 2.0,
            SCREW_D / 2.0,
            (CSK_D - SCREW_D) / 2.0,
            pnt=cq.Vector(0.0, PLATE_T, gz),
            dir=cq.Vector(0.0, -1.0, 0.0),
        )
    )

cutters = bore.val().fuse(*cones)

# ---------------- assembly ----------------
result = plate.union(arm).union(tip).cut(cutters)
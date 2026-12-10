import cadquery as cq

# ---------------- parameters ----------------
# Working frame = as-mounted: wall is the XZ plane (y=0), +Y points out of the wall, +Z is up.
PLATE_W, PLATE_H, PLATE_T = 44.0, 80.0, 7.0
CORNER_R, FACE_R = 10.0, 1.6
SCREW_Z = 28.0                      # screw holes at z = +/- 28
THRU_D, CB_D, CB_DEPTH = 5.2, 9.6, 3.4

ARM_W, ARM_T = 18.0, 14.0           # arm cross-section (along wall / in-plane)
BALL_R = 9.0

# arm centre-line in the YZ plane: out of the wall and gently rising, tip curled up
pts = [(3.0, -16.0), (25.0, -4.0), (47.0, 10.0), (66.0, 26.0)]
T0 = (0.95, 0.31)                   # start tangent (out of the wall)
T1 = (0.766, 0.643)                 # end tangent (40 deg up -> self supporting when printed)


class JunctionSelector(cq.selectors.Selector):
    """edges of the loop where the arm breaks out of the plate front face"""

    def __init__(self):
        super().__init__()

    def filter(self, objectList):
        keep = []
        for o in objectList:
            c = o.Center()
            if 6.5 < c.y < 7.5 and -23.0 < c.z < -5.0 and abs(c.x) < 14.0:
                keep.append(o)
        return keep


# ---------------- base plate ----------------
plate = cq.Workplane("XZ").rect(PLATE_W, PLATE_H).extrude(-PLATE_T)
plate = plate.edges("|Y").fillet(CORNER_R)
plate = plate.faces(">Y").edges().fillet(FACE_R)

# counterbored screw holes (counterbore on the front face)
cut = None
for z in (SCREW_Z, -SCREW_Z):
    thru = cq.Workplane("XZ", origin=(0, -2.0, z)).circle(THRU_D / 2).extrude(-(PLATE_T + 4.0))
    cb = cq.Workplane("XZ", origin=(0, PLATE_T, z)).circle(CB_D / 2).extrude(CB_DEPTH)
    cut = thru if cut is None else cut.union(thru)
    cut = cut.union(cb)
plate = plate.cut(cut)

# ---------------- arm ----------------
path = cq.Workplane("YZ").spline(pts, tangents=[T0, T1]).val()
prof = cq.Plane(origin=(0, pts[0][0], pts[0][1]), xDir=(1, 0, 0), normal=(0, T0[0], T0[1]))
arm = cq.Workplane(prof).ellipse(ARM_W / 2, ARM_T / 2).sweep(cq.Workplane(obj=path))

# ---------------- rounded ball tip ----------------
bx = pts[-1][0] - 1.5 * T1[0]
bz = pts[-1][1] - 1.5 * T1[1]
ball = cq.Workplane("XY", origin=(0, bx, bz)).sphere(BALL_R)

hook = plate.union(arm).union(ball)

# blend the arm into the plate (concave fillet on the intersection loop)
hook = hook.edges(JunctionSelector()).fillet(2.5)

# ---------------- print orientation: back face flat on the bed ----------------
result = hook.rotate((0, 0, 0), (1, 0, 0), 90)
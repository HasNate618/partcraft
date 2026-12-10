import cadquery as cq

# ---------------- parameters ----------------
BASE_R    = 55.0     # base disc radius
TUBE_R    = 9.5      # cradle tube radius
BEND_R    = 20.0     # radius of the V-bend at the bottom of the cradle
LOW_Z     = 207.0    # height of the lowest point of the cradle centreline
TIP_X     = 45.0     # half width of the cradle (centreline)
POST_TOP  = 205.0    # top of the post

# ---------------- base + post (revolved profile) ----------------
base = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(50, 0)
    .lineTo(55, 5)
    .lineTo(55, 9)
    .spline([(50, 13), (28, 24), (15, 42), (13, 60), (10.5, 140), (9.0, POST_TOP)],
            includeCurrent=True)
    .lineTo(0, POST_TOP)
    .close()
    .revolve(360, (0, 0), (0, 1))
)

# ---------------- cradle: swept tube, symmetric V ----------------
ZC = LOW_Z + BEND_R                     # arc centre height  = 227
Z_TAN = ZC - BEND_R * 0.70710678        # tangent height     = 212.858
X_TAN = BEND_R * 0.70710678             # tangent x          = 14.142
TIP_Z = Z_TAN + (TIP_X - X_TAN)         # 45 deg arms        = 243.716

path = (
    cq.Workplane("XZ")
    .moveTo(-TIP_X, TIP_Z)
    .lineTo(-X_TAN, Z_TAN)
    .threePointArc((0, LOW_Z), (X_TAN, Z_TAN))
    .lineTo(TIP_X, TIP_Z)
)

prof_plane = cq.Plane(origin=(-TIP_X, 0, TIP_Z),
                      xDir=(0, 1, 0),
                      normal=(0.70710678, 0, -0.70710678))
cradle = cq.Workplane(prof_plane).circle(TUBE_R).sweep(path)

# rounded tips
tips = (
    cq.Workplane("XY", origin=(-TIP_X, 0, TIP_Z)).sphere(TUBE_R)
    .union(cq.Workplane("XY", origin=(TIP_X, 0, TIP_Z)).sphere(TUBE_R))
)

# ---------------- combine ----------------
result = base.union(cradle).union(tips)
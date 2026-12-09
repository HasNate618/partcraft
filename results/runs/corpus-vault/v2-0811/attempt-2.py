import cadquery as cq
from math import sqrt

R = sqrt(2.0) / 2.0          # cos45 = sin45

# ---------------- parameters (mm) ----------------
BASE_L, BASE_W, BASE_T = 70.0, 64.0, 6.0     # flat mounting flange
PLATE_W, PLATE_T, PLATE_L = 50.0, 6.0, 56.5  # inclined motor plate
FOOT_X, FOOT_Z = -16.0, 0.0                  # ramp back-face lower edge (inside base)
BORE_D = 22.5                                # NEMA-17 pilot boss clearance
HOLE_PITCH = 31.0                            # NEMA-17 screw pattern
M3_CLR, M4_CLR = 3.4, 4.5
SCREW_X, SCREW_Y = 26.0, 25.0

u = (R, 0.0, R)      # up-slope direction of the motor face
n = (-R, 0.0, R)     # motor-face outward normal (up + back)

# ---------------- flat base flange ----------------
base = cq.Workplane("XY").box(BASE_L, BASE_W, BASE_T, centered=(True, True, False))

# ---------------- 45 deg inclined motor plate ----------------
# back face of the plate lies in the plane z = x + 16
cx = FOOT_X + (PLATE_L / 2.0) * u[0] + (PLATE_T / 2.0) * n[0]
cz = FOOT_Z + (PLATE_L / 2.0) * u[2] + (PLATE_T / 2.0) * n[2]
plate = (
    cq.Workplane("XY")
    .box(PLATE_L, PLATE_W, PLATE_T)
    .rotate((0, 0, 0), (0, 1, 0), -45.0)
    .translate((cx, 0.0, cz))
)

bracket = base.union(plate)

# fillet the concave joint where the ramp meets the flange
bracket = bracket.edges(cq.NearestToPointSelector((-10.0, 0.0, BASE_T))).fillet(4.0)

# round the four vertical corners of the flange
bracket = (
    bracket.edges("|Z")
    .filter(lambda e: abs(e.Center().x) > 0.5 * BASE_L - 6.0 and abs(e.Center().y) > 0.5 * BASE_W - 6.0)
    .fillet(4.0)
)

# ---------------- motor bolt pattern on the inclined face ----------------
face_o = (
    FOOT_X + (PLATE_L / 2.0) * u[0] + PLATE_T * n[0],
    0.0,
    FOOT_Z + (PLATE_L / 2.0) * u[2] + PLATE_T * n[2],
)
motor_cut = (
    cq.Workplane(cq.Plane(origin=face_o, xDir=u, normal=n))
    .circle(BORE_D / 2.0)
    .pushPoints([
        (HOLE_PITCH / 2.0, HOLE_PITCH / 2.0),
        (-HOLE_PITCH / 2.0, HOLE_PITCH / 2.0),
        (HOLE_PITCH / 2.0, -HOLE_PITCH / 2.0),
        (-HOLE_PITCH / 2.0, -HOLE_PITCH / 2.0),
    ])
    .circle(M3_CLR / 2.0)
    .extrude(-14.0)
)
bracket = bracket.cut(motor_cut.val())

# ---------------- flange fixing holes ----------------
base_cut = (
    cq.Workplane("XY", origin=(0.0, 0.0, -1.0))
    .pushPoints([
        (SCREW_X, SCREW_Y), (-SCREW_X, SCREW_Y),
        (SCREW_X, -SCREW_Y), (-SCREW_X, -SCREW_Y),
    ])
    .circle(M4_CLR / 2.0)
    .extrude(BASE_T + 6.0)
)
bracket = bracket.cut(base_cut.val())

result = bracket
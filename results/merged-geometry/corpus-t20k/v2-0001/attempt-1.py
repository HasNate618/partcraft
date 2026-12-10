import cadquery as cq
from math import cos, sin, radians

# ---------------- parameters (mm) ----------------
WALL      = 5.0      # bracket wall thickness
GAP       = 42.0     # inner clearance over the door (fits doors up to ~40 mm)
WIDTH     = 150.0    # extent across the door face (Y)
DROP      = 100.0    # how far both legs hang down each side of the door
CHAMF     = 3.0      # relief at the inner top corners (rounded door edges)

PEG_Z     = -45.0    # height of peg roots (below the top of the door)
PEG_LEN   = 30.0
PEG_R0    = 7.0      # peg root radius
PEG_R1    = 4.0      # peg tip radius
PEG_ANG   = 45.0     # upward sweep of the horns (self supporting)
PEG_YS    = (-55.0, 0.0, 55.0)

X_OUT = GAP + WALL   # outer face of the front leg = 47

# ---------------- the inverted-U bracket ----------------
# profile drawn in the XZ plane (local x -> global X, local y -> global Z)
# z = 0 is the underside of the top bridge = top edge of the door
pts = [
    (-WALL, -DROP),          # bottom of back leg, outer
    (-WALL,  WALL),          # up the back, over the top
    (X_OUT,  WALL),
    (X_OUT, -DROP),          # down the front face, outer
    (GAP,    -DROP),         # bottom of front leg, inner
    (GAP,    -CHAMF),        # up the front leg inner face
    (GAP - CHAMF, 0.0),      # chamfer clear of rounded door edge
    (CHAMF,  0.0),
    (0.0,    -CHAMF),
    (0.0,    -DROP),         # down the back leg inner face
]

bracket = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(WIDTH / 2.0, both=True)
)

# ---------------- the three hook horns ----------------
a = radians(PEG_ANG)
u = cq.Vector(cos(a), 0.0, sin(a))   # out of the door face and upwards


def make_peg(y0):
    p0 = cq.Vector(X_OUT, y0, PEG_Z)          # root, half buried in the plate
    p1 = p0 + u.multiply(PEG_LEN)             # tip centre
    s0 = cq.Workplane(cq.Plane(origin=p0, xDir=(0, 1, 0), normal=u)).circle(PEG_R0)
    s1 = cq.Workplane(cq.Plane(origin=p1, xDir=(0, 1, 0), normal=u)).circle(PEG_R1)
    peg = s0.add(s1).loft()
    tip = cq.Workplane(cq.Plane(origin=p1, xDir=(0, 1, 0), normal=u)).sphere(PEG_R1)
    return peg.union(tip)


result = bracket
for y in PEG_YS:
    result = result.union(make_peg(y))

result = result.clean()
import cadquery as cq
import math

# ---------------- parameters ----------------
W, D, H = 100.0, 80.0, 110.0
WALL = 4.0
BASE_T = 8.0
PUCK_D = 60.0
PUCK_DEPTH = 8.0
SLOT_W = 13.0
ANG = 68.0

A = math.radians(90.0 - ANG)          # 22 deg lean-back
TAN = math.tan(A)
SN, CS = math.sin(A), math.cos(A)     # 0.37461, 0.92718

Y0, Z0 = -14.0, 8.0                   # leaning face passes through (Y0, Z0)
def faceY(z):
    return Y0 + (z - Z0) * TAN

n = (0.0, -CS, SN)                    # outward normal of leaning face
u = (0.0,  SN, CS)                    # up-slope direction on the face

GROOVE_FLOOR = 4.0
groove_back_off = SLOT_W / CS         # horizontal offset for 13mm perpendicular
y_gb = faceY(GROOVE_FLOOR)
y_gf = y_gb - groove_back_off
y_lip_top = faceY(BASE_T) - groove_back_off
y_top = faceY(H)

# ---------------- single outer profile: base + lip + leaning wedge ----------------
prof_pts = [
    (-D/2, 0.0),
    ( D/2, 0.0),
    ( D/2, H),
    ( y_top, H),
    ( y_gb, GROOVE_FLOOR),
    ( y_gf, GROOVE_FLOOR),
    ( y_lip_top, BASE_T),
    (-D/2, BASE_T),
]
body = (
    cq.Workplane("YZ")
    .polyline(prof_pts)
    .close()
    .extrude(W)
    .translate((-W/2, 0, 0))
)

# ---------------- hollow from the back (4mm walls, 8mm base) ----------------
FRONT_WALL = 12.0                     # leaning front wall thickness (perp)
off = FRONT_WALL / CS
cav_pts = [
    (faceY(BASE_T) + off, BASE_T),
    (D/2 + 5, BASE_T),
    (D/2 + 5, H - WALL),
    (faceY(H - WALL) + off, H - WALL),
]
body = body.cut(
    cq.Workplane("YZ")
    .polyline(cav_pts)
    .close()
    .extrude(W - 2 * WALL)
    .translate((-(W - 2 * WALL) / 2, 0, 0))
)

# ---------------- wireless puck pocket (60 dia x 8 deep) ----------------
PUCK_CZ = 73.5
pc = cq.Vector(0, faceY(PUCK_CZ), PUCK_CZ)

def cyl_along_n(centre, r, back, front):
    """cylinder of radius r from centre-back*n to centre+front*n"""
    c = (
        cq.Workplane("XY")
        .circle(r)
        .extrude(back + front)
        .rotate((0, 0, 0), (1, 0, 0), ANG)
    )
    o = centre + cq.Vector(-n[0] * back, -n[1] * back, -n[2] * back)
    return c.translate((o.x, o.y, o.z))

body = body.cut(cyl_along_n(pc, PUCK_D / 2, PUCK_DEPTH, 6.0))

# ---------------- cable pass-through (10 dia) ----------------
hc = pc + cq.Vector(0, -u[1] * 20.0, -u[2] * 20.0)
body = body.cut(cyl_along_n(hc, 5.0, 20.0, 3.0))

# ---------------- soften the two front vertical corners of the base ----------------
front_verts = body.edges("|Z").filter(
    lambda e: e.center().y < -D / 2 + 1.0 and e.center().z < BASE_T + 1.0
)
body = front_verts.fillet(6.0)

result = body
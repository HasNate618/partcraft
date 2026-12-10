import cadquery as cq

# ---------------- dimensions (mm) ----------------
W          = 24.0     # overall axial length
R_FLANGE   = 15.5     # flange outer radius (31 mm OD)
R_BODY     = 13.0     # body radius between flanges
FLANGE_W   =  2.5     # axial thickness of each retaining flange
R_GROOVE   = 10.5     # groove bottom radius
GROOVE_HW  =  4.5     # groove half width at body surface
FLAT_HW    =  2.0     # half length of straight groove bottom
SEAT_R     =  1.5     # fillet radius of the cord seat
R_BORE     =  3.0     # 6 mm axle bore

half = W / 2.0
zf   = half - FLANGE_W

# ---------------- revolved profile (x = radius, y = axial) ----------------
pts = [
    (R_BORE,   -half),
    (R_FLANGE, -half),
    (R_FLANGE, -zf),
    (R_BODY,   -zf),
    (R_BODY,   -GROOVE_HW),
    (R_GROOVE, -FLAT_HW),
    (R_GROOVE,  FLAT_HW),
    (R_BODY,    GROOVE_HW),
    (R_BODY,    zf),
    (R_FLANGE,  zf),
    (R_FLANGE,  half),
    (R_BORE,    half),
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

def _r(v):
    return (v.x ** 2 + v.y ** 2) ** 0.5

# rounded cord seat: fillet both groove bottom corners
def seat_edge(e):
    if e.geomType() != "CIRCLE":
        return False
    c = e.Center()
    return abs(_r(c) - R_GROOVE) < 1e-3 and abs(abs(c.z) - FLAT_HW) < 1e-3

body = body.edges(seat_edge).fillet(SEAT_R)

# deburr axle bore
def bore_edge(e):
    if e.geomType() != "CIRCLE":
        return False
    c = e.Center()
    return abs(_r(c) - R_BORE) < 1e-3 and abs(abs(c.z) - half) < 1e-3

body = body.edges(bore_edge).chamfer(0.6)

# deburr flange rims
def rim_edge(e):
    if e.geomType() != "CIRCLE":
        return False
    c = e.Center()
    return abs(_r(c) - R_FLANGE) < 1e-3 and abs(abs(c.z) - half) < 1e-3

body = body.edges(rim_edge).chamfer(0.8)

result = body
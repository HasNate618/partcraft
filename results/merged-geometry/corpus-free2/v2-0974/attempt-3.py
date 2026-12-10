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

prof = cq.Workplane("XZ").polyline(pts).close()

def vsel(wp, x, y):
    """Workplane holding the single vertex nearest to (x, y) in plane coords."""
    return wp.vertices(cq.selectors.NearestToPointSelector((x, y)))

# chamfer axle bore entry edges
prof = prof.chamfer2D(0.6, vsel(prof, R_BORE, -half).union(vsel(prof, R_BORE, half)))

# chamfer the two flange rims (soft entry for the cord)
prof = prof.chamfer2D(0.8, vsel(prof, R_FLANGE, -half).union(vsel(prof, R_FLANGE, half)))

# round out the cord seat corners
prof = prof.fillet2D(SEAT_R, vsel(prof, R_GROOVE, -FLAT_HW).union(vsel(prof, R_GROOVE, FLAT_HW)))

result = prof.revolve(360, (0, 0, 0), (0, 0, 1))

result = body
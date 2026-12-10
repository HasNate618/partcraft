import cadquery as cq

# ---------------- parameters (mm) ----------------
D_OUT   = 150.0        # overall diameter
H       = 15.0         # overall height / lip height
WALL    = 2.5          # side wall thickness
FLOOR   = 3.0          # bottom floor thickness
RIM_W   = 6.0          # flat rim width around the top
POT_D   = 60.0         # plant pot diameter to seat
REC_D   = 62.0         # recess diameter (1 mm radial clearance for the pot)
REC_DEP = 1.5          # recess depth

R_OUT = D_OUT / 2.0            # 75.0
R_IN  = R_OUT - WALL           # 72.5
R_RIM = R_OUT - RIM_W          # 69.0
R_REC = REC_D / 2.0            # 31.0
CH    = R_IN - R_RIM           # 3.5 -> 45 deg inner chamfer, self supporting

# ---------------- revolved cross section ----------------
pts = [
    (0.0,   0.0),              # bottom centre
    (R_OUT, 0.0),              # bottom outer
    (R_OUT, H),                # top outer
    (R_RIM, H),                # rim inner edge (6 mm flat rim)
    (R_IN,  H - CH),           # 45 deg inner flare down to the wall
    (R_IN,  FLOOR),            # inner wall
    (R_REC, FLOOR),            # tray floor out to recess lip
    (R_REC, FLOOR - REC_DEP),  # recess wall
    (0.0,   FLOOR - REC_DEP),  # recess floor
]

profile = cq.Workplane("XZ").polyline(pts).close()
body = profile.revolve(360, (0, 0, 0), (0, 0, 1))


def ring(r, z, tol=1e-4):
    """selector for a full circular edge of radius r at height z"""
    def pred(e):
        bb = e.BoundingBox()
        return (abs(bb.zmin - z) < tol and abs(bb.zmax - z) < tol and
                abs(bb.xmin + r) < tol and abs(bb.xmax - r) < tol and
                abs(bb.ymin + r) < tol and abs(bb.ymax - r) < tol)
    return pred


def soft(wp, r, z, rad):
    try:
        return wp.edges(ring(r, z)).fillet(rad)
    except Exception:
        return wp


# ---------------- softening fillets ----------------
body = soft(body, R_OUT, 0.0,        2.0)   # outer bottom edge
body = soft(body, R_IN,  FLOOR,      3.0)   # floor to wall
body = soft(body, R_IN,  H - CH,     1.5)   # wall to 45 deg flare
body = soft(body, R_OUT, H,          1.0)   # outer top edge
body = soft(body, R_RIM, H,          0.6)   # rim inner edge
body = soft(body, R_REC, FLOOR,      0.6)   # recess lip
body = soft(body, R_REC, FLOOR - REC_DEP, 0.5)  # recess floor corner

result = body
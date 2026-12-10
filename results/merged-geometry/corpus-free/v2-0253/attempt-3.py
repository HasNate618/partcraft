import cadquery as cq

# ---------------- parameters (mm) ----------------
D_OUT   = 150.0        # overall diameter
H       = 15.0         # overall height / lip height
WALL    = 2.5          # side wall thickness
FLOOR   = 3.0          # bottom floor thickness
RIM_W   = 6.0          # flat rim width around the top
REC_D   = 62.0         # recess dia (1 mm radial clearance for a 60 mm pot)
REC_DEP = 1.5          # recess depth

R_OUT = D_OUT / 2.0            # 75.0
R_IN  = R_OUT - WALL           # 72.5
R_RIM = R_OUT - RIM_W          # 69.0
R_REC = REC_D / 2.0            # 31.0
CH    = R_IN - R_RIM           # 3.5 -> 45 deg inner flare, self supporting

# ---------------- base solid ----------------
body = cq.Workplane("XY").circle(R_OUT).extrude(H)

# main cavity (2.5 mm wall, 3 mm floor) up to the start of the rim flare
body = body.cut(
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(R_IN)
    .extrude(H - CH - FLOOR)
)

# 45 deg inner flare that leaves a 6 mm wide flat rim around the top
cone = cq.Solid.makeCone(R_IN, R_RIM, CH, cq.Vector(0, 0, H - CH), cq.Vector(0, 0, 1))
body = body.cut(cq.Workplane("XY").add(cone))

# recessed centre so the 60 mm pot seats flush
body = body.cut(
    cq.Workplane("XY").workplane(offset=FLOOR - REC_DEP).circle(R_REC).extrude(REC_DEP + 1.0)
)


def ring(r, z, tol=1e-4):
    """select a full circular edge of radius r at height z"""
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
body = soft(body, R_OUT, 0.0,                  2.0)   # outer bottom edge
body = soft(body, R_IN,  FLOOR,                3.0)   # floor to wall
body = soft(body, R_IN,  H - CH,               1.5)   # wall to 45 deg flare
body = soft(body, R_OUT, H,                    1.0)   # outer top edge
body = soft(body, R_RIM, H,                    0.6)   # rim inner edge
body = soft(body, R_REC, FLOOR,                0.6)   # recess lip
body = soft(body, R_REC, FLOOR - REC_DEP,      0.5)   # recess floor corner

result = body
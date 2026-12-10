import cadquery as cq

# ---------------- parameters (mm) ----------------
OD = 80.0
R = OD / 2.0                 # 40.0 outer radius
H = 90.0                     # overall height
WALL = 3.0
BORE_R = R - WALL            # 37.0 inner radius of the cup pocket
BASE_H = 20.0                # solid base height
HOLE_R = 5.0                 # 10 mm dia centre drain hole
FLANGE_W = 5.0               # radial width of flange
FLANGE_TOP = H - 10.0        # 80.0 -> flange upper face 10 mm below the rim
FLANGE_TH = 4.0
FLANGE_BOT = FLANGE_TOP - FLANGE_TH

# ---------------- revolved profile (x = radius, y = height) ----------------
pts = [
    (HOLE_R, 0.0),                     # drain hole, bottom
    (R, 0.0),                          # outer bottom edge
    (R, FLANGE_BOT),                   # outer wall up to flange underside
    (R + FLANGE_W, FLANGE_BOT),        # flange underside
    (R + FLANGE_W, FLANGE_TOP),        # flange rim
    (R, FLANGE_TOP),                   # flange top face
    (R, H),                            # outer wall up to the rim
    (BORE_R, H),                       # rim wall
    (BORE_R, BASE_H),                  # cup pocket wall down to base
    (HOLE_R, BASE_H),                  # base top face
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)


def ring(wp, rad, z, tol=0.15):
    """All full circular edges of the current solid at radius `rad`, height `z`."""
    out = []
    for e in wp.val().Edges():
        if e.geomType() != "CIRCLE":
            continue
        c = e.Center()
        bb = e.BoundingBox()
        if abs((bb.xmax - bb.xmin) / 2.0 - rad) < tol and abs(c.z - z) < tol:
            out.append(e)
    if not out:
        raise RuntimeError("no edge at r=%.2f z=%.2f" % (rad, z))
    return out


# ---------------- edge finishing ----------------
# rim chamfers (outer and inner)
body = body.chamfer(1.0, edgeList=ring(body, R, H))
body = body.chamfer(1.0, edgeList=ring(body, BORE_R, H))
# bottom outer fillet, drain hole entry chamfer
body = body.fillet(1.5, ring(body, R, 0.0))
body = body.chamfer(1.0, edgeList=ring(body, HOLE_R, 0.0))
# concave blends: flange-to-wall, pocket floor, hole-to-floor
body = body.fillet(3.0, ring(body, R, FLANGE_TOP))
body = body.fillet(4.0, ring(body, BORE_R, BASE_H))
body = body.fillet(2.0, ring(body, HOLE_R, BASE_H))

result = body
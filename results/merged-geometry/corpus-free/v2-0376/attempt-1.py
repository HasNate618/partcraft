import cadquery as cq

# ---------------- parameters (mm) ----------------
OD = 80.0
R = OD / 2.0                 # 40.0 outer radius
H = 90.0                     # overall height
WALL = 3.0
BORE_R = R - WALL            # 37.0 inner radius of cup pocket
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
    (BORE_R, H),                       # rim thickness
    (BORE_R, BASE_H),                  # cup pocket wall down to base
    (HOLE_R, BASE_H),                  # base top face
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---------------- edge finishing (order chosen so selectors stay unique) ----------------
# top rim chamfers
body = body.edges(cq.NearestToPointSelector((R, 0, H))).chamfer(1.0)
body = body.edges(cq.NearestToPointSelector((BORE_R, 0, H))).chamfer(1.0)
# bottom outer fillet and drain-hole entry chamfer
body = body.edges(cq.NearestToPointSelector((R, 0, 0))).fillet(1.5)
body = body.edges(cq.NearestToPointSelector((HOLE_R, 0, 0))).chamfer(1.0)
# concave blends: flange-to-wall, pocket floor, hole-to-floor
body = body.edges(cq.NearestToPointSelector((R, 0, FLANGE_TOP))).fillet(3.0)
body = body.edges(cq.NearestToPointSelector((BORE_R, 0, BASE_H))).fillet(4.0)
body = body.edges(cq.NearestToPointSelector((HOLE_R, 0, BASE_H))).fillet(2.0)

result = body
import cadquery as cq
import math

# ---------- design parameters (mm) ----------
W = 160.0                       # overall width
D = 100.0                       # base depth
H = 80.0                        # overall height
THETA = math.radians(55.0)      # tablet/screen angle above horizontal

LIP_H = 20.0                    # front lip height
LIP_TOP = 8.0                   # depth of flat top of the lip
LIP_SEAT = 10.0                 # length of lip seat face (normal to incline)

# Seat valley: lip inner-top corner C, seat face perpendicular to incline so
# the tablet's lower edge lies flat on it and the lip stops it sliding down.
C = (LIP_TOP, LIP_H)
V = (C[0] + LIP_SEAT * math.sin(THETA),
     C[1] - LIP_SEAT * math.cos(THETA))
TOP_Y = V[0] + (H - V[1]) / math.tan(THETA)

# ---------- wedge body ----------
profile = [
    (0.0, 0.0),
    (D, 0.0),
    (D, H),
    (TOP_Y, H),
    V,
    C,
    (0.0, LIP_H),
]

body = (
    cq.Workplane("YZ")
    .polyline(profile)
    .close()
    .extrude(W)
)
bb = body.val().BoundingBox()
body = body.translate((-(bb.xmin + bb.xmax) / 2.0, 0.0, 0.0))

# ---------- softened edges ----------
body = body.edges("|Z").fillet(6.0)                                        # four vertical corners
body = body.edges(cq.selectors.NearestToPointSelector((0.0, D, H))).fillet(6.0)   # rear deck edge
body = body.edges(cq.selectors.NearestToPointSelector((0.0, 0.0, LIP_H))).fillet(3.0)  # lip top edge

# ---------- stylus groove in the rear deck ----------
GROOVE_R = 5.5
GROOVE_L = 100.0
GROOVE_Y = (TOP_Y + D) / 2.0
groove = cq.Solid.makeCylinder(
    GROOVE_R, GROOVE_L,
    cq.Vector(-GROOVE_L / 2.0, GROOVE_Y, H),
    cq.Vector(1.0, 0.0, 0.0),
)
body = body.cut(cq.Workplane(obj=groove))

result = body
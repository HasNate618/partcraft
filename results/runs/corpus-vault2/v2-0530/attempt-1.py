import math
import cadquery as cq

# ---- parameters (mm) -------------------------------------------------
BASE_W, BASE_D, BASE_T = 80.0, 60.0, 3.0     # 80 x 60 footprint, 3 mm base plate
LIP_H, LIP_T = 12.0, 3.0                     # 12 mm front lip, 3 mm wall
REST_T = 5.0                                 # 5 mm thick back rest
ANG = 65.0                                   # phone leans back 65 deg from horizontal
PHONE_T = 9.0                                # assumed phone thickness
REST_TOP = 70.0                              # top of back rest (z)
FRONT = BASE_D / 2.0                         # front edge y = +30
Y0 = 17.8                                    # back-rest front face where it meets base top

# ---- base plate ------------------------------------------------------
base = cq.Workplane("XY").box(BASE_W, BASE_D, BASE_T, centered=(True, True, False))
# round the two rear corners so nothing digs into a table edge
base = base.edges("|Z").filter(lambda e: e.center().y < 0).fillet(10.0)

# ---- front lip (full width, 12 mm proud of the base) -----------------
lip = (
    cq.Workplane("XY")
    .box(BASE_W, LIP_T, LIP_H, centered=(True, True, False))
    .translate((0, FRONT - LIP_T / 2.0, BASE_T))
)

# ---- back rest: 5 mm plate inclined 65 deg ---------------------------
a = math.radians(ANG)
run = (REST_TOP - BASE_T) / math.tan(a)          # horizontal run of the incline
off = REST_T / math.sin(a)                       # horizontal offset back face
sink = 1.0                                       # bury bottom in the base plate
y_low = Y0 + (BASE_T - sink) / math.tan(a)       # front face at z = sink
y_top = y_low - (REST_TOP - sink) / math.tan(a)  # front face at z = REST_TOP
pts = [
    (y_low, sink),
    (y_top, REST_TOP),
    (y_top - off, REST_TOP),
    (y_low - off, sink),
]
rest = cq.Workplane("YZ").polyline(pts).close().extrude(BASE_W / 2.0, both=True)

# ---- combine ---------------------------------------------------------
result = base.union(lip).union(rest).clean()

# sanity: the phone must clear the lip and lie on the back rest
phone_corner_y = Y0 + PHONE_T * math.sin(a)
print("phone bottom-front corner y = %.2f (lip face at %.2f)" % (phone_corner_y, FRONT - LIP_T))
print("back rest top front y = %.2f, base rear y = %.2f" % (y_top, -FRONT))
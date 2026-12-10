import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 85.0      # overall width  (X)
D        = 75.0      # base depth    (Y)
T        = 7.0       # base thickness (Z)
BACK_H   = 90.0      # backrest height above base top
RAKE     = 18.0      # backrest rake from vertical (deg)
WALL     = 6.0       # wall thickness (backrest + front lip)
SLOT     = 18.0      # slot width between lip and backrest
LIP_H    = 15.0      # front lip height
CABLE_D  = 8.0       # cable pass-through diameter

ra  = math.radians(RAKE)
run = BACK_H * math.tan(ra)          # horizontal run of rake
bt  = WALL / math.cos(ra)            # horizontal thickness of raked wall

yf  = WALL + SLOT                    # backrest front face @ base top  (24)
yb  = yf + bt                        # backrest back  face @ base top
yft = yf + run                       # backrest front face @ top
ybt = yb + run                       # backrest back  face @ top
zt  = T + BACK_H                     # top of backrest

# ---------------- side profile (depth y, height z) ----------------
pts = [(0.0, 0.0),        # A front-bottom
       (D, 0.0),          # B back-bottom
       (D, T),            # C base back-top
       (yb, T),           # D concave: backrest back / base top
       (ybt, zt),         # E backrest top-back
       (yft, zt),         # F backrest top-front
       (yf, T),           # G concave: backrest front / slot floor
       (WALL, T),         # H slot floor / lip inner
       (WALL, LIP_H),     # I lip top-inner
       (0.0, LIP_H)]      # J lip top-outer

wp = cq.Workplane("XY").moveTo(*pts[0])
for p in pts[1:]:
    wp = wp.lineTo(*p)
wp = wp.close()

# 2D corner fillets (radius < adjacent edge length, >= rim fillet radius)
corner_r = [((0.0, 0.0), 3.0),      # A
            ((D, 0.0), 3.0),        # B
            ((D, T), 3.0),          # C
            ((yb, T), 3.0),         # D concave
            ((ybt, zt), 2.5),       # E
            ((yft, zt), 2.5),       # F
            ((yf, T), 3.0),         # G concave
            ((WALL, T), 2.0),       # H
            ((WALL, LIP_H), 2.0),   # I
            ((0.0, LIP_H), 2.5)]    # J

for pt, r in corner_r:
    wp = wp.vertices(cq.selectors.NearestToPointSelector(pt)).fillet(r)

solid = wp.extrude(W)

# orient: sketch depth -> Y, sketch height -> Z, extrusion -> X (centred)
solid = solid.rotate((0, 0, 0), (1, 1, 1), 120).translate((-W / 2.0, 0, 0))

# ---------------- two 8 mm cable pass-throughs ----------------
holes = (cq.Workplane("XY")
         .pushPoints([(-30.0, 15.0), (30.0, 15.0)])
         .circle(CABLE_D / 2.0)
         .extrude(20.0))
solid = solid.cut(holes)

# ---------------- rounded rim on both side faces ----------------
solid = solid.faces(">X").edges().fillet(1.5)
solid = solid.faces("<X").edges().fillet(1.5)

# ---------------- soften cable hole rims ----------------
solid = solid.edges(cq.selectors.BoxSelector((-40, 5, -1), (-20, 25, 8))).fillet(0.8)
solid = solid.edges(cq.selectors.BoxSelector((20, 5, -1), (40, 25, 8))).fillet(0.8)

result = solid
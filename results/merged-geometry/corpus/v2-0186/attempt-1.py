import cadquery as cq
import math

T = 6.0          # base thickness
L, W = 90.0, 50.0
H = 40.0         # overall height
ANG = 30.0
CW, CD = 25.0, 15.0     # channel width / depth
WALL = 4.0
CWID = CW + 2*WALL      # cushion width = 33
X0 = 10.0               # cushion start
X1 = 80.0               # cushion end
NOSE = 12.0             # vertical nose height
tan = math.tan(math.radians(ANG))

# cushion profile in XZ
nose_top = (X0, T + NOSE)                 # (10,18)
crest_x = X0 + (H - (T+NOSE))/tan         # 48.1
# incline line: z = 0.57735x + 12.2265
# crest front fillet R5 (tangent to incline and crest)
cfc = (crest_x + (5.0 - 5.0*math.sin(math.radians(ANG))) + 0.0, 35.0)  # center
# computed values
cx_front = 49.44
cbc = (X1 - 2.5, 35.0)   # crest-back fillet center (77.5,35)
t1 = (46.94, 39.33)      # tangent on incline
t2 = (49.44, 40.0)       # tangent on crest
t3 = (77.5, 40.0)
t4 = (X1, 37.5)
m1 = (10.67, 17.62)      # nose-top fillet arc midpoint
a1s = (X0, 15.12)        # nose-top arc start on nose face
a1e = (12.5, 19.45)      # nose-top arc end on incline
m2 = (48.15, 39.83)
m3 = (79.41, 39.62)

prof = (cq.Workplane("XZ", origin=(0, CWID/2, 0))
        .moveTo(X0, T)
        .lineTo(*nose_top)
        .threePointArc(m1, a1e)
        .lineTo(*t1)
        .threePointArc(m2, t2)
        .lineTo(*t3)
        .threePointArc(m3, t4)
        .lineTo(X1, T)
        .close())
cushion = prof.extrude(CWID)

# channel cutter profile
f1 = (15.196, T)         # offset incline meets base top
f2 = (46.94, 24.33)      # offset incline tangent point
f3 = (49.44, 25.0)       # under crest
mf = (48.15, 24.83)
cut_prof = (cq.Workplane("XZ", origin=(0, CW/2, 0))
            .moveTo(X0, T)
            .lineTo(*nose_top)
            .lineTo(*t1)
            .threePointArc(m2, t2)
            .lineTo(*t3)
            .threePointArc(m3, t4)
            .lineTo(X1, H-CD)
            .lineTo(*f3)
            .threePointArc(mf, f2)
            .lineTo(*f1)
            .close())
cutter = cut_prof.extrude(CW)

cushion = cushion.cut(cutter)

# base
base = cq.Workplane("XY").box(L, W, T, centered=(False, True, False))
base = base.edges("|Z").fillet(5.0)
base = base.edges(">Z").fillet(2.9)
base = base.edges("<Z").fillet(2.9)

part = base.union(cushion)

# small fillet on the thin-wall (front) region edges first
try:
    thin = part.edges(lambda e: abs(e.Center().z - T) < 0.05 and e.Center().x < 17.5 and abs(e.Center().y) > 12.0)
    part = thin.fillet(1.4)
except Exception as ex:
    print("thin fillet failed:", ex)

# junction loop fillet where cushion meets base top
try:
    loop = part.edges(lambda e: abs(e.Center().z - T) < 0.05 and (abs(e.Center().y) > 12.0 or e.Center().x > 17.0))
    part = loop.fillet(4.0)
except Exception as ex:
    print("junction fillet failed:", ex)

# channel concave floor edges + wall top edges
try:
    ch = part.edges(lambda e: abs(abs(e.Center().y) - CW/2) < 0.05 and e.Center().z > 6.2)
    part = ch.fillet(1.4)
except Exception as ex:
    print("channel fillet failed:", ex)

result = part
print("volume", result.val().Volume())
print("bbox", result.val().BoundingBox())
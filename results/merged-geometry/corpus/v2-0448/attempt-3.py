import cadquery as cq
import math

W, D, H_F, H_B = 320.0, 240.0, 12.0, 110.0
WALL, LIP_H, LIP_T, R = 5.0, 60.0, 8.0, 4.0
slope = (H_B - H_F) / D

def fillet_2d(vertex, d1, d2, r):
    """tangent pts + arc midpoint for a 2D fillet at `vertex`."""
    v = cq.Vector(vertex[0], vertex[1], 0.0)
    a = cq.Vector(d1[0], d1[1], 0.0).normalized()
    b = cq.Vector(d2[0], d2[1], 0.0).normalized()
    ang = math.acos(max(-1.0, min(1.0, a.dot(b))))
    t = r / math.tan(ang / 2.0)
    p1, p2 = v + a * t, v + b * t
    c = v + (a + b).normalized() * (r / math.sin(ang / 2.0))
    mid = c + (v - c).normalized() * r
    return (p1.x, p1.y), (p2.x, p2.y), (mid.x, mid.y)

V1 = (0.0, 0.0)                     # front bottom
V2 = (D, 0.0)                       # back bottom
V3 = (D, H_B)                       # back top
y4, z4 = LIP_T, H_F + slope * LIP_T # lip back / deck junction
V4 = (y4, z4)
s4 = math.hypot(D - y4, H_B - z4)
u4 = ((D - y4) / s4, (H_B - z4) / s4)   # unit vector V4 -> V3

t1a, t1b, m1 = fillet_2d(V1, (0, 1), (1, 0), R)
t2a, t2b, m2 = fillet_2d(V2, (-1, 0), (0, 1), R)
t3a, t3b, m3 = fillet_2d(V3, (0, -1), (-u4[0], -u4[1]), R)
t4a, t4b, m4 = fillet_2d(V4, u4, (0, 1), R)

prof = (cq.Workplane("YZ")
        .moveTo(*t1b)
        .lineTo(*t2a)
        .threePointArc(m2, t2b)
        .lineTo(*t3a)
        .threePointArc(m3, t3b)
        .lineTo(*t4a)
        .threePointArc(m4, t4b)
        .lineTo(y4, LIP_H - R)
        .threePointArc((y4 / 2.0, LIP_H), (0.0, LIP_H - R))
        .lineTo(*t1a)
        .threePointArc(m1, t1b)
        .close())

solid = prof.extrude(W)
solid = solid.edges("|Z").fillet(R)

# ---------------- inner cavity: 5 mm walls, open bottom ----------------
ang = math.atan2(H_B - H_F, D)
zc = H_F - WALL * math.cos(ang)          # inner deck plane through (dy, zc)
y0 = WALL * math.sin(ang)

def z_in(y):
    return zc + slope * (y - y0)

yf, yb = LIP_T, D - WALL
inner = (cq.Workplane("YZ")
         .polyline([(yf, -1.0), (yb, -1.0), (yb, z_in(yb)), (yf, z_in(yf))])
         .close()
         .extrude(W - 2 * WALL)
         .translate((WALL, 0, 0)))

result = solid.cut(inner)

# ---------------- five 30 x 8 ventilation slots ----------------
def slot(cx, cy):
    zc0, h = 40.0, 80.0
    s = cq.Workplane("XY", origin=(cx, cy, zc0)).rect(22, 8).extrude(h)
    s = s.union(cq.Workplane("XY", origin=(cx + 11, cy, zc0)).circle(4).extrude(h))
    s = s.union(cq.Workplane("XY", origin=(cx - 11, cy, zc0)).circle(4).extrude(h))
    return s

cutter = None
for cx in (32.0, 96.0, 160.0, 224.0, 288.0):
    s = slot(cx, 150.0)
    cutter = s if cutter is None else cutter.union(s)

result = result.cut(cutter)
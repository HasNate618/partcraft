import cadquery as cq
import math

W, D, H = 220.0, 150.0, 200.0
T_SIDE = 8.0
T_BACK = 5.0
T_FLOOR = 5.0
T_LIP = 5.0
LIP_H = 20.0
R_TOP = 30.0
FIL = 4.0
A = math.radians(12.0)
tn, cs = math.tan(A), math.cos(A)
y_bb = D - H * tn                 # rear outer face at z = 0
off = T_BACK / cs                 # horizontal offset of the tilted inner face

def y_in(z):
    return y_bb + z * tn - off

sh = R_TOP * (1.0 - math.cos(math.radians(45.0)))

def side_profile(wp):
    return (wp.moveTo(0, 0)
              .lineTo(y_bb, 0)          # bottom
              .lineTo(D, H)             # 12 deg rear edge
              .lineTo(R_TOP, H)         # top
              .threePointArc((R_TOP - sh, H - sh), (0, H - R_TOP))   # R30 front-top corner
              .close())

left = side_profile(cq.Workplane("YZ")).extrude(T_SIDE)
right = side_profile(cq.Workplane("YZ", origin=(W - T_SIDE, 0, 0))).extrude(T_SIDE)

# --- tilted back panel, 5 mm perpendicular thickness, full width
n_in = cq.Vector(0, -cs, math.sin(A))
back = (cq.Workplane(cq.Plane(origin=(0, y_bb, 0), xDir=(1, 0, 0), normal=n_in))
        .moveTo(0, -10).lineTo(W, -10).lineTo(W, 215).lineTo(0, 215).close()
        .extrude(T_BACK))

# --- bottom shelf / floor
floor = (cq.Workplane("XY")
         .box(W - 2 * T_SIDE, y_bb, T_FLOOR, centered=False)
         .translate((T_SIDE, 0, 0)))

# --- front lip 20 mm tall
lip = (cq.Workplane("XY")
       .box(W - 2 * T_SIDE, T_LIP, LIP_H, centered=False)
       .translate((T_SIDE, 0, 0)))

part = left.union(right).union(back).union(floor).union(lip)

# trim the tilted panel flush at z = 0 and z = H
trim = (cq.Workplane("XY").box(340, 400, H, centered=False).translate((-60, -80, 0)))
part = part.intersect(trim)

solid = part.val()

# --- 4 mm fillets on the concave interior edges (+ lip top)
targets = [
    ((T_SIDE, y_in(5), 5), (T_SIDE, y_in(H), H)),
    ((W - T_SIDE, y_in(5), 5), (W - T_SIDE, y_in(H), H)),
    ((T_SIDE, y_in(5), 5), (W - T_SIDE, y_in(5), 5)),
    ((T_SIDE, T_LIP, T_FLOOR), (T_SIDE, y_in(5), 5)),
    ((W - T_SIDE, T_LIP, T_FLOOR), (W - T_SIDE, y_in(5), 5)),
    ((T_SIDE, T_LIP, T_FLOOR), (W - T_SIDE, T_LIP, T_FLOOR)),
    ((T_SIDE, T_LIP, LIP_H), (W - T_SIDE, T_LIP, LIP_H)),
]

def seg_dist(p, a, b):
    ab = b - a
    t = (p - a).dot(ab) / ab.dot(ab)
    t = max(0.0, min(1.0, t))
    return (p - (a + ab * t)).Length

segs = [(cq.Vector(*a), cq.Vector(*b)) for a, b in targets]

picked = []
for e in solid.Edges():
    try:
        p0, p1 = e.startPoint(), e.endPoint()
    except Exception:
        continue
    L = (p1 - p0).Length
    for a, b in segs:
        if (abs(L - (b - a).Length) < 1.0
                and seg_dist(p0, a, b) < 0.4 and seg_dist(p1, a, b) < 0.4):
            picked.append(e)
            break

try:
    solid = solid.fillet(FIL, picked)
except Exception:
    for e in picked:
        try:
            solid = solid.fillet(FIL, [e])
        except Exception:
            pass

result = cq.Workplane("XY").add(solid)
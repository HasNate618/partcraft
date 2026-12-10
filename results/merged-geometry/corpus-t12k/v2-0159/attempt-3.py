import cadquery as cq
from math import sqrt

# ---------------- dimensions (mm) ----------------
# outer dia 95, base 6 thick, rim 4 tall x 3 wide,
# 2 mm drainage groove at 70 mm dia, underside recessed 1 mm

verts = [
    (0.0, 1.0),     # 0  recess ceiling on the axis
    (42.5, 1.0),    # 1  recess ceiling / recess wall
    (42.5, 0.0),    # 2  recess wall / bottom foot face
    (47.5, 0.0),    # 3  bottom outer edge
    (47.5, 10.0),   # 4  rim top outer edge
    (44.5, 10.0),   # 5  rim top inner edge
    (44.5, 6.0),    # 6  rim root / floor
    (36.0, 6.0),    # 7  groove outer lip
    (36.0, 4.5),    # 8  groove outer floor
    (34.0, 4.5),    # 9  groove inner floor
    (34.0, 6.0),    # 10 groove inner lip
    (0.0, 6.0),     # 11 floor on the axis
]

# corner rounding radii (0 = leave straight; the two axis points stay sharp
# because they are not real 3D edges)
radii = [0.0, 0.45, 0.45, 1.2, 1.2, 0.8, 2.0, 0.4, 0.4, 0.4, 0.4, 0.0]


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def mul(a, s):
    return (a[0] * s, a[1] * s)


def unit(a):
    L = sqrt(a[0] * a[0] + a[1] * a[1])
    return (a[0] / L, a[1] / L)


rad2 = sqrt(2.0)
n = len(verts)
a_pts, b_pts, mids = [], [], []

for i in range(n):
    cur = verts[i]
    prv = verts[(i - 1) % n]
    nxt = verts[(i + 1) % n]
    r = radii[i]
    if r <= 0.0:
        a_pts.append(cur)
        b_pts.append(cur)
        mids.append(None)
    else:
        d_in = unit(sub(cur, prv))    # direction pointing back along incoming edge
        d_out = unit(sub(nxt, cur))   # direction of outgoing edge
        t1 = sub(cur, mul(d_in, r))   # tangent point on incoming edge
        t2 = add(cur, mul(d_out, r))  # tangent point on outgoing edge
        c = add(t1, sub(t2, cur))     # arc centre (all corners are 90 deg)
        m = add(c, mul(unit(sub(d_in, d_out)), r))  # arc midpoint
        a_pts.append(t1)
        b_pts.append(t2)
        mids.append(m)

wp = cq.Workplane("XZ").moveTo(*a_pts[0])
for i in range(n):
    if mids[i] is not None:
        wp = wp.threePointArc(mids[i], b_pts[i])
    wp = wp.lineTo(*a_pts[(i + 1) % n])
wp = wp.close()

solid = wp.revolve(360, (0, 0, 0), (0, 0, 1)).val().clean()
if not solid.isValid():
    solid = solid.fix()
result = cq.Workplane(obj=solid)
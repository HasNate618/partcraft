import cadquery as cq
import math

BW, BH, BT = 50.0, 80.0, 8.0      # backplate width, height, thickness
ARM_T, ARM_W = 6.0, 40.0          # arm thickness, arm width
h = ARM_T / 2.0

# ---------------- backplate ----------------
plate = cq.Workplane("XY").box(BW, BT, BH).translate((0, BT/2.0, BH/2.0))
selR = cq.selectors.BoxSelector((BW/2-1.5, -1, BH-1.5), (BW/2+1.5, BT+1, BH+1.5))
selL = cq.selectors.BoxSelector((-BW/2-1.5, -1, BH-1.5), (-BW/2+1.5, BT+1, BH+1.5))
plate = plate.edges(selR).fillet(10).edges(selL).fillet(10)

# ---------------- hook arm (swept curved band, YZ side profile) ----------------
ctrl = [(4.0, 44.0), (14.0, 40.5), (26.0, 37.6), (38.0, 37.2),
        (48.0, 39.0), (56.0, 44.0), (62.0, 50.5), (65.5, 58.5)]

def catmull(pts, n=14):
    P = [pts[0]] + list(pts) + [pts[-1]]
    res = []
    for i in range(len(P) - 3):
        p0, p1, p2, p3 = P[i], P[i+1], P[i+2], P[i+3]
        for j in range(n):
            t = j / float(n)
            t2 = t * t
            t3 = t2 * t
            def f(a, b, c, d):
                return 0.5 * (2*b + (-a+c)*t + (2*a - 5*b + 4*c - d)*t2 + (-a + 3*b - 3*c + d)*t3)
            res.append((f(p0[0], p1[0], p2[0], p3[0]), f(p0[1], p1[1], p2[1], p3[1])))
    res.append(pts[-1])
    return res

cl = catmull(ctrl, 14)
top, bot = [], []
for i in range(len(cl)):
    y0, z0 = cl[max(i-1, 0)]
    y1, z1 = cl[min(i+1, len(cl)-1)]
    ty, tz = y1 - y0, z1 - z0
    L = math.hypot(ty, tz)
    ny, nz = -tz / L, ty / L
    top.append((cl[i][0] + h*ny, cl[i][1] + h*nz))
    bot.append((cl[i][0] - h*ny, cl[i][1] - h*nz))

arm_wp = cq.Workplane("YZ").moveTo(*top[0]).spline(top[1:], includeCurrent=True)
arm_wp = arm_wp.lineTo(*bot[-1]).spline(list(reversed(bot))[1:], includeCurrent=True).close()
arm = arm_wp.extrude(ARM_W/2.0, both=True)

body = plate.union(arm)

# ---------------- countersunk mounting holes (on plate centreline) ----------------
body = body.cut(cq.Workplane("XY").box(1, 1, 1))  # placeholder no-op removed below
body = plate.union(arm)
for zc in (20.0, 60.0):
    thru = cq.Solid.makeCylinder(2.5, 14.0, cq.Vector(0, -3.0, zc), cq.Vector(0, 1, 0))
    csk = cq.Solid.makeCone(5.0, 2.5, 2.5, cq.Vector(0, BT, zc), cq.Vector(0, -1, 0))
    body = body.cut(thru)
    body = body.cut(csk)

result = body
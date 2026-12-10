import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PLATE_D = 70.0
PLATE_R = PLATE_D / 2.0
PLATE_T = 5.0
ARM_W   = 30.0          # cradle / arm width (X)
ARM_T   = 8.0           # arm thickness
H       = ARM_T / 2.0

# ---------------- helpers ----------------
def dirn(a, b):
    du, dv = b[0] - a[0], b[1] - a[1]
    L = math.hypot(du, dv)
    return (du / L, dv / L)

def arcp(c, R, a0, a1, n):
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        out.append((c[0] + R * math.cos(a), c[1] + R * math.sin(a)))
    return out

# ---------------- hook centreline in the YZ plane (y, z) ----------------
cl = []
cl.append((4.0, 0.0))                                     # buried in backplate
cl.append((69.0, 0.0))                                    # straight projecting arm
cl += arcp((69.0, 32.0), 32.0, -90.0, 0.0, 24)[1:]        # bend up  -> (101, 32)
cl.append((101.0, 44.0))                                  # short vertical rise
cl += arcp((63.0, 44.0), 38.0, 0.0, 90.0, 24)[1:]         # curl back -> (63, 82)
cl.append((51.0, 82.0))                                   # cradle lip

# ---------------- offset the centreline into a closed outline ----------------
def offset_points(pts, h):
    n = len(pts)
    dirs = [dirn(pts[i], pts[i + 1]) for i in range(n - 1)]
    L, R = [], []
    for i in range(n):
        if i == 0:
            d = dirs[0]
            nx, ny = -d[1], d[0]
            L.append((pts[i][0] + h * nx, pts[i][1] + h * ny))
            R.append((pts[i][0] - h * nx, pts[i][1] - h * ny))
        elif i == n - 1:
            d = dirs[-1]
            nx, ny = -d[1], d[0]
            L.append((pts[i][0] + h * nx, pts[i][1] + h * ny))
            R.append((pts[i][0] - h * nx, pts[i][1] - h * ny))
        else:
            d1, d2 = dirs[i - 1], dirs[i]
            n1 = (-d1[1], d1[0])
            n2 = (-d2[1], d2[0])
            mx, my = n1[0] + n2[0], n1[1] + n2[1]
            ml = math.hypot(mx, my)
            mx, my = mx / ml, my / ml
            t = h / max(0.25, mx * n1[0] + my * n1[1])
            L.append((pts[i][0] + t * mx, pts[i][1] + t * my))
            R.append((pts[i][0] - t * mx, pts[i][1] - t * my))
    return L, R

Lp, Rp = offset_points(cl, H)
outline = Lp + Rp[::-1]

# hook solid: profile in YZ plane, extruded +/-15 mm in X
hook = (cq.Workplane("YZ")
        .polyline(outline).close()
        .extrude(ARM_W / 2.0, both=True))

# ---------------- round backplate: 0..5 mm in Y ----------------
front = cq.Plane(origin=(0, PLATE_T, 0), xDir=(1, 0, 0), normal=(0, -1, 0))
plate = cq.Workplane(front).circle(PLATE_R).extrude(PLATE_T)

body = plate.union(hook).clean()

# ---------------- two countersunk screw holes ----------------
zc = 22.0
through = (cq.Workplane("XZ")
           .pushPoints([(0, zc), (0, -zc)])
           .circle(2.5)
           .extrude(20.0, both=True))

cones = None
for zz in (zc, -zc):
    c = cq.Solid.makeCone(2.5, 5.5, 3.0,
                          pnt=cq.Vector(0, PLATE_T - 3.0, zz),
                          dir=cq.Vector(0, 1, 0))
    cones = c if cones is None else cones.fuse(c)

result = body.cut(through).cut(cones).clean()
import cadquery as cq
import math

# ---------- dimensions (mm) ----------
L, H_BACK, H_NOSE = 60.0, 20.0, 4.0      # length, height at back, height at nose
W_BACK, W_NOSE = 30.0, 20.0              # width at back, width at nose
R_NOSE, R_BACK = 1.2, 2.6                # edge rounding

# ---------- body: lofted tapered wedge ----------
def section_wire(x, w, h, r):
    return (cq.Workplane("YZ")
            .workplane(offset=x)
            .center(0.0, h / 2.0)
            .rect(w, h)
            .vertices().fillet(r)
            .wire().val())

body = cq.Solid.makeLoft([section_wire(0.0, W_NOSE, H_NOSE, R_NOSE),
                          section_wire(L, W_BACK, H_BACK, R_BACK)], ruled=True)
part = cq.Workplane("XY").newObject([body])

# ---------- grip grooves (floor face) ----------
grooves = []
x = 8.0
while x <= L - 4.0:
    grooves.append(cq.Solid.makeBox(1.6, 70.0, 2.0, cq.Vector(x - 0.8, -35.0, -1.2)))
    x += 5.0

# ---------- grip grooves (door-contact slope) ----------
theta = math.atan2(H_BACK - H_NOSE, L)
c, s = math.cos(theta), math.sin(theta)
slope_len = math.hypot(L, H_BACK - H_NOSE)
sp = cq.Plane(origin=(0, 0, H_NOSE), xDir=(c, 0, s), normal=(-s, 0, c))

t = 9.0
while t <= slope_len - 6.0:
    g = cq.Workplane(sp).box(1.6, 70.0, 2.0).translate(
        cq.Vector(t * c - 0.2 * s, 0.0, H_NOSE + t * s + 0.2 * c))
    grooves.append(g.val())
    t += 5.0

tool = grooves[0]
for g in grooves[1:]:
    tool = tool.fuse(g)
part = part.cut(cq.Workplane("XY").newObject([tool]))

# ---------- keyring / finger pull hole ----------
hole = cq.Solid.makeCylinder(2.25, 60.0, cq.Vector(54.0, -30.0, 13.0), cq.Vector(0, 1, 0))
part = part.cut(cq.Workplane("XY").newObject([hole]))

result = part
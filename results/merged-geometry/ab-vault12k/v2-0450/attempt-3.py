import cadquery as cq
from math import sin, cos, radians, pi

TILT = 15.0
th = radians(TILT)
UY, UZ = sin(th), cos(th)
NY, NZ = cos(th), -sin(th)
OY, OZ = -8.0, 14.0

def g(a, b):
    return (OY + UY * a + NY * b, OZ + UZ * a + NZ * b)

def arc(cx, cy, r0, r1, t0, t1, n=24):
    out = []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        r = r0 + (r1 - r0) * i / n
        out.append((cx + r * cos(t), cy + r * sin(t)))
    return out

ARM_R, ARM_X, ARM_BACK, ARM_TOP, ARM_A0 = 2.5, 78.0, 6.2, 175.0, 168.0

p  = [(ARM_A0, 0.0), (ARM_A0, 2.2)]
p += arc(ARM_A0 + 4.0, 2.2, 4.0, 4.0, pi, pi / 2.0, 8)[1:]
p += [(ARM_TOP, ARM_BACK)]
p += arc(ARM_TOP, 0.0, ARM_BACK, ARM_BACK, pi / 2.0, -pi / 2.0, 16)[1:]
p += [(167.0, -ARM_BACK)]
p += arc(167.0, -ARM_BACK - 5.0, 5.0, 2.5, pi / 2.0, pi / 2.0 + 1.5 * pi, 24)[1:]

pts3 = [cq.Vector(ARM_X, *g(a, b)) for a, b in p]
spine = cq.Wire.makePolygon(pts3)
prof = cq.Workplane(cq.Plane(origin=pts3[0], xDir=cq.Vector(1, 0, 0),
                             normal=cq.Vector(0, NY, NZ))).circle(ARM_R)
arm = prof.sweep(spine, isFrenet=False)
sol = arm.val()
print("npts", len(p), "valid", sol.isValid(), "vol", sol.Volume(),
      "solids", len(sol.Solids()), "shells", len(sol.Shells()))
print("bbox", sol.BoundingBox().xmin, sol.BoundingBox().xmax)
result = sol
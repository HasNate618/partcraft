import cadquery as cq
import math

GRIP_R = 22.0
LOBES = 24
GROOVE = 1.0
TWIST = 55.0
SECTIONS = 10

def twisted_star(r_out, r_in, n, z0, z1, twist_deg, sections):
    wires = []
    for i in range(sections + 1):
        t = i / float(sections)
        z = z0 + (z1 - z0) * t
        off = math.radians(twist_deg) * t
        pts = []
        for k in range(2 * n):
            a = math.pi * k / n + off
            r = r_out if k % 2 == 0 else r_in
            pts.append(cq.Vector(r * math.cos(a), r * math.sin(a), z))
        wires.append(cq.Wire.makePolygon(pts))
    return cq.Solid.makeLoft(wires, ruled=True)

starA = twisted_star(GRIP_R, GRIP_R - GROOVE, LOBES, 10.0, 30.0, TWIST, SECTIONS)
starB = twisted_star(GRIP_R, GRIP_R - GROOVE, LOBES, 10.0, 30.0, -TWIST, SECTIONS)

cyl = cq.Workplane("XY").workplane(offset=10.0).circle(GRIP_R).extrude(18.0)
res = cyl.intersect(cq.Workplane("XY").add(starA))
print("after first intersect, solids:", len(res.solids().vals()))
res2 = res.intersect(cq.Workplane("XY").add(starB))
print("after second intersect, solids:", len(res2.solids().vals()))
result = res2
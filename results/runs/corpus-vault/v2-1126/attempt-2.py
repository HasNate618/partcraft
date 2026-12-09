import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
GRIP_R   = 22.0     # knurled grip radius (44 mm dia)
HUB_R    = 12.0     # hub radius (24 mm dia)
HUB_H    = 6.0      # hub height below the skirt
SKIRT_H  = 10.0     # 45 deg conical skirt height
GRIP_Z1  = 28.0     # top of knurled cylinder
DOME     = 1.6      # dome rise above GRIP_Z1

LOBES    = 30       # knurl ridges per direction
GROOVE   = 1.0      # knurl groove depth
TWIST    = 55.0     # degrees of twist per direction
SECTIONS = 15
KZ0, KZ1 = SKIRT_H, GRIP_Z1 + 2.0   # knurl cutter span

BORE_D   = 8.5      # rod clearance bore
HEX_AF   = 13.4     # M8 hex nut across flats + clearance
HEX_D    = HEX_AF / math.cos(math.pi / 6.0)   # circumscribed dia
POCKET_TOP = 1.0    # pocket ceiling height (z)

# ---------------- solid body ----------------
hub   = cq.Solid.makeCylinder(HUB_R, HUB_H, cq.Vector(0, 0, -HUB_H), cq.Vector(0, 0, 1))
skirt = cq.Solid.makeCone(HUB_R, GRIP_R, SKIRT_H, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
grip  = cq.Solid.makeCylinder(GRIP_R, GRIP_Z1 - SKIRT_H, cq.Vector(0, 0, SKIRT_H), cq.Vector(0, 0, 1))

# spherical cap: radius through (GRIP_R, GRIP_Z1) and (0, GRIP_Z1+DOME)
d  = GRIP_Z1 - 0.0
Rs = (GRIP_R ** 2 + DOME ** 2) / (2.0 * DOME)
zc = GRIP_Z1 + DOME - Rs
a1 = math.degrees(math.asin((GRIP_Z1 - zc) / Rs))
dome = cq.Solid.makeSphere(Rs, cq.Vector(0, 0, zc), cq.Vector(0, 0, 1), a1, 90.0)

body = cq.Workplane("XY").add(hub).add(skirt).add(grip).add(dome).combine()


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


starA = twisted_star(GRIP_R, GRIP_R - GROOVE, LOBES, KZ0, KZ1, TWIST, SECTIONS)
starB = twisted_star(GRIP_R, GRIP_R - GROOVE, LOBES, KZ0, KZ1, -TWIST, SECTIONS)

knob = body.intersect(cq.Workplane("XY").add(starA)).intersect(cq.Workplane("XY").add(starB))

# ---------------- bore + nut pocket ----------------
bore = (cq.Workplane("XY").workplane(offset=-HUB_H - 1.0)
        .circle(BORE_D / 2.0).extrude(19.0))
pocket = (cq.Workplane("XY").workplane(offset=-HUB_H - 1.0)
          .polygon(6, HEX_D).extrude(POCKET_TOP + HUB_H + 1.0))

knob = knob.cut(bore).cut(pocket)

result = knob.clean()
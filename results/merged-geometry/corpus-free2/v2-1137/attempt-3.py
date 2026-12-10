import cadquery as cq
import math

# ---------------- parameters ----------------
H      = 20.0      # total height
N      = 240       # spline samples (multiple of 5 lobes -> hits tips & valleys)
# bottom section: across points 32 (R=16), valley 9  -> lobe width ~8 mm
# top section:    tips 15.4,               valley 9.8 -> lobe width ~5 mm
Rt0, Rv0, p0 = 16.0, 9.0, 1.0
Rt1, Rv1, p1 = 15.4, 9.8, 2.6


def profile_pts(z, Rt, Rv, p):
    """Closed polar star profile: 5 tips, smooth rounded lobes.
    r(t) = Rv + (Rt-Rv) * (0.5*(1+cos(5t)))^p"""
    pts = []
    for i in range(N):
        th = 2.0 * math.pi * i / N
        c = 0.5 * (1.0 + math.cos(5.0 * th))
        r = Rv + (Rt - Rv) * (c ** p)
        pts.append(cq.Vector(r * math.cos(th), r * math.sin(th), z))
    return pts


bottom_wire = cq.Wire.assembleEdges([cq.Edge.makeSpline(profile_pts(0.0, Rt0, Rv0, p0), periodic=True)])
top_wire    = cq.Wire.assembleEdges([cq.Edge.makeSpline(profile_pts(H,   Rt1, Rv1, p1), periodic=True)])

knob = cq.Solid.makeLoft([bottom_wire, top_wire], ruled=True)

# ---------------- bores ----------------
# 5.2 mm through hole for the bolt shank
knob = knob.cut(cq.Solid.makeCylinder(2.6, 40.0, cq.Vector(0, 0, -10.0), cq.Vector(0, 0, 1)))
# 9 mm counterbore, 6 mm deep, from the underside (bolt head pocket)
knob = knob.cut(cq.Solid.makeCylinder(4.5, 7.0, cq.Vector(0, 0, -1.0), cq.Vector(0, 0, 1)))

# soften the crown rim for a comfortable grip
knob = cq.Workplane("XY").add(knob).edges(">Z").fillet(1.2)

result = knob
import cadquery as cq

# ---------------- parameters (mm) ----------------
L = 120.0        # length, nose -> heel
W = 40.0         # width
H = 25.0         # height at the heel
NOSE = 2.5       # height at the nose (slips under the door)
R_BACK = 6.0     # edge rounding at the heel section
R_NOSE = 1.0     # edge rounding at the nose section
C = 0.70710678

def section(x, h, r):
    """Closed wire: rounded rectangle W x h sitting on z=0, in plane X=x."""
    w2 = W / 2.0 - r
    h2 = h / 2.0 - r
    zc = h / 2.0

    def P(u, v):                       # u = y offset, v = z offset from centre
        return cq.Vector(x, u, v + zc)

    e = []
    e.append(cq.Edge.makeLine(P(-w2, -h / 2.0), P(w2, -h / 2.0)))          # bottom
    e.append(cq.Edge.makeThreePointArc(P(w2, -h / 2.0),
                                       P(w2 + C * r, -h2 - C * r),
                                       P(W / 2.0, -h2)))                   # BR
    e.append(cq.Edge.makeLine(P(W / 2.0, -h2), P(W / 2.0, h2)))            # right
    e.append(cq.Edge.makeThreePointArc(P(W / 2.0, h2),
                                       P(w2 + C * r, h2 + C * r),
                                       P(w2, h / 2.0)))                    # TR
    e.append(cq.Edge.makeLine(P(w2, h / 2.0), P(-w2, h / 2.0)))            # top
    e.append(cq.Edge.makeThreePointArc(P(-w2, h / 2.0),
                                       P(-w2 - C * r, h2 + C * r),
                                       P(-W / 2.0, h2)))                   # TL
    e.append(cq.Edge.makeLine(P(-W / 2.0, h2), P(-W / 2.0, -h2)))          # left
    e.append(cq.Edge.makeThreePointArc(P(-W / 2.0, -h2),
                                       P(-w2 - C * r, -h2 - C * r),
                                       P(-w2, -h / 2.0)))                  # BL
    try:
        return cq.Wire.assembleEdges(e)
    except Exception:
        return cq.Wire.combine(e)[0]

wedge = cq.Solid.makeLoft([section(0.0, NOSE, R_NOSE),
                           section(L, H, R_BACK)], True)
result = cq.Workplane(obj=wedge)

# ---------------- grip grooves in the sole ----------------
gr = 3.0
depth = 2.2
for x in (18.0, 32.0, 46.0, 60.0, 74.0, 88.0, 102.0):
    cyl = cq.Solid.makeCylinder(gr, 26.0,
                                cq.Vector(x, -13.0, depth - gr),
                                cq.Vector(0, 1, 0))
    result = result.cut(cq.Workplane(obj=cyl))

# ---------------- lanyard hole through the width ----------------
hole = cq.Solid.makeCylinder(2.5, 60.0,
                             cq.Vector(108.0, -30.0, 17.0),
                             cq.Vector(0, 1, 0))
result = result.cut(cq.Workplane(obj=hole))

result = result.clean()
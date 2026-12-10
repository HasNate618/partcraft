import cadquery as cq
from cadquery import Vector
from math import sin, cos, radians

# ---------------- dimensions (mm) ----------------
W       = 90.0    # overall width  (X)
DEPTH   = 85.0    # base depth     (Y) - books sit on this
BASE_T  = 7.0     # base thickness (Z)
PLATE_T = 9.0     # back plate thickness (Y)
PLATE_H = 110.0   # back plate height (Z)

HAND_X  = 22.0    # hand centre offset from middle
HAND_Y  = 30.0    # palm centre (Y)
HAND_Z  = 63.0    # palm centre (Z)
PALM_W  = 26.0
PALM_H  = 22.0
PALM_T  = 9.0
PALM_R  = 8.0

parts = []

# ---------------- L shaped body: base + back plate ----------------
prof = (cq.Workplane("YZ", origin=(-W/2, 0, 0))
        .moveTo(0, 0).lineTo(DEPTH, 0).lineTo(DEPTH, BASE_T)
        .lineTo(PLATE_T, BASE_T).lineTo(PLATE_T, PLATE_H)
        .lineTo(0, PLATE_H).close())

def fil2d(wp, pt, r):
    return wp.vertices(cq.selectors.NearestToPointSelector(pt)).fillet(r)

prof = fil2d(prof, (-W/2, DEPTH,   BASE_T),  5)   # front top edge of base
prof = fil2d(prof, (-W/2, PLATE_T, BASE_T), 12)   # inner corner (gusset)
prof = fil2d(prof, (-W/2, PLATE_T, PLATE_H), 4)   # plate top front
prof = fil2d(prof, (-W/2, 0.0,     PLATE_H), 4)   # plate top back

parts.append(prof.extrude(W).val())

# ---------------- arms + tiny hands ----------------
for sx in (-1.0, 1.0):
    off = Vector(sx * HAND_X, HAND_Y, HAND_Z)

    # forearm : tapered cone from plate out to the wrist
    p0 = Vector(sx * 14.0, 6.0, 46.0)
    p1 = Vector(sx * 22.0, 31.0, 52.0)
    dv = p1 - p0
    L = (dv.x**2 + dv.y**2 + dv.z**2) ** 0.5
    parts.append(cq.Solid.makeCone(9.5, 7.0, L, p0, dv))

    # palm : rounded slab standing in the X-Z plane, pressing the books
    palm = (cq.Workplane("XZ").rect(PALM_W, PALM_H).vertices().fillet(PALM_R)
            .extrude(PALM_T / 2.0, both=True).translate(off).val())
    parts.append(palm)

    # four fingers, splayed
    for x0, ang in zip((-8.7, -2.9, 2.9, 8.7), (-18.0, -6.0, 6.0, 18.0)):
        base = Vector(x0, 0.0, -6.0)
        d = Vector(sin(radians(ang)), 0.0, cos(radians(ang)))
        r1, r2, Lc = 3.1, 2.5, 29.0
        cone = cq.Solid.makeCone(r1, r2, Lc, base, d)
        ctr = Vector(base.x + d.x * (Lc + 0.5 * r2), 0.0,
                     base.z + d.z * (Lc + 0.5 * r2))
        parts.append(cone.translate(off))
        parts.append(cq.Solid.makeSphere(r2, ctr).translate(off))

    # thumb, splayed outwards
    ta = 52.0
    tb = Vector(sx * 5.0, 0.0, -4.0)
    td = Vector(sx * sin(radians(ta)), 0.0, cos(radians(ta)))
    tL, tr1, tr2 = 14.0, 3.4, 2.7
    tcone = cq.Solid.makeCone(tr1, tr2, tL, tb, td)
    tctr = Vector(tb.x + td.x * (tL + 0.5 * tr2), 0.0,
                  tb.z + td.z * (tL + 0.5 * tr2))
    parts.append(tcone.translate(off))
    parts.append(cq.Solid.makeSphere(tr2, tctr).translate(off))

# ---------------- fuse to one solid ----------------
fused = parts[0].fuse(*parts[1:])
sl = fused.solids()
result = sl[0] if len(sl) == 1 else fused
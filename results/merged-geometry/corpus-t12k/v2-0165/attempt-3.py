import cadquery as cq

# ---------------- main dimensions (mm) ----------------
W       = 30.0    # width of the flat back section
T       = 3.0     # wall / plate thickness
HBACK   = 120.0   # height of the flat back section
GAP     = 35.0    # internal gap for the door
DEPTH_U = 45.0    # overall depth of the over-door U bend
LEGDROP = 45.0    # how far the rear leg drops down the back of the door

YF   = -T                 # -3   front face of the back plate
YI   = 0.0                # 0    door-side face of the back plate
YB   = YF + DEPTH_U       # 42   rear face of the U
YLEG = YI + GAP           # 35   inner face of the rear leg
ZTOP = HBACK + T          # 123  top of the U
ZLEG = ZTOP - LEGDROP     # 78   bottom of the rear leg

# ---------------- flat back section + over-door U ----------------
# profile drawn in the YZ plane, extruded 30 mm in X
pts = [
    (YF, 0.0),
    (YF, ZTOP),
    (YB, ZTOP),
    (YB, ZLEG),
    (YLEG, ZLEG),
    (YLEG, HBACK),
    (YI, HBACK),
    (YI, 0.0),
]

body = cq.Workplane("YZ", origin=(-W / 2.0, 0.0, 0.0)).moveTo(pts[0][0], pts[0][1])
for p in pts[1:]:
    body = body.lineTo(p[0], p[1])
body = body.close().extrude(W)


def inbox(e, p0, p1):
    """True if every vertex of edge e lies inside the box p0..p1."""
    for v in e.Vertices():
        c = v.Center().toTuple()
        for i in range(3):
            lo, hi = min(p0[i], p1[i]) - 1e-4, max(p0[i], p1[i]) + 1e-4
            if c[i] < lo or c[i] > hi:
                return False
    return True


def fil(wp, r, p0, p1):
    sol = wp.val()
    es = [e for e in sol.Edges() if inbox(e, p0, p1)]
    if not es:
        return wp
    try:
        return wp.newObject([sol.fillet(r, es)])
    except TypeError:
        return wp.edges(cq.selectors.BoxSelector(p0, p1)).fillet(r)


# concave bends where the door slips in (2.5 mm radius)
body = fil(body, 2.5, (-16, YI - 0.7, HBACK - 0.7), (16, YI + 0.7, HBACK + 0.7))
body = fil(body, 2.5, (-16, YLEG - 0.7, HBACK - 0.7), (16, YLEG + 0.7, HBACK + 0.7))
# convex top edges (3 mm radius)
body = fil(body, 3.0, (-16, YF - 0.7, ZTOP - 0.7), (16, YF + 0.7, ZTOP + 0.7))
body = fil(body, 3.0, (-16, YB - 0.7, ZTOP - 0.7), (16, YB + 0.7, ZTOP + 0.7))
# bottom of the rear leg (2 mm radius)
body = fil(body, 2.0, (-16, YLEG - 0.7, ZLEG - 0.7), (16, YLEG + 0.7, ZLEG + 0.7))
body = fil(body, 2.0, (-16, YB - 0.7, ZLEG - 0.7), (16, YB + 0.7, ZLEG + 0.7))
# bottom of the back plate (1.2 mm radius)
body = fil(body, 1.2, (-16, YF - 0.7, -0.7), (16, YF + 0.7, 0.7))
body = fil(body, 1.2, (-16, YI - 0.7, -0.7), (16, YI + 0.7, 0.7))

# ---------------- forward towel hook, 8 mm rod ----------------
R    = 4.0            # rod radius
ZA   = 20.0           # hook arm centreline height
YS   = -1.0           # start of the arm (buried in the back plate)
YBD  = -25.0          # where the bend starts
YL   = YBD - R        # -29, centreline of the up-turned lip
ZL   = ZA + R + 8.0   # 32, i.e. a 12 mm lip above the arm centreline

mid = (YBD - R * 0.70711, ZA + R * (1.0 - 0.70711))

path = (
    cq.Workplane("YZ")
    .moveTo(YS, ZA)
    .lineTo(YBD, ZA)
    .threePointArc(mid, (YL, ZA + R))
    .lineTo(YL, ZL)
)

hook = cq.Workplane("XZ", origin=(0.0, YS, ZA)).circle(R).sweep(path)

# tapered boss where the 8 mm rod meets the 3 mm plate
cone = (
    cq.Workplane("XZ", origin=(0.0, -4.0, ZA))
    .circle(6.5)
    .workplane(offset=8.0)
    .circle(R)
    .loft()
)

part = body.union(hook).union(cone)

# round off the tip of the lip
part = fil(part, 1.5, (-5.0, YL - R - 0.7, ZL - 0.7), (5.0, YL + R + 0.7, ZL + 0.7))

result = part
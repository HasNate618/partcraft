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


def fil(wp, r, pred):
    es = [e for e in wp.val().Edges() if pred(e)]
    if not es:
        return wp
    return wp.fillet(r, edgeList=es)


# concave bends where the door slips in
body = fil(body, 2.5, lambda e: abs(e.Center().z - HBACK) < 0.01
           and (abs(e.Center().y - YI) < 0.6 or abs(e.Center().y - YLEG) < 0.6))
# convex top edges
body = fil(body, 3.0, lambda e: abs(e.Center().z - ZTOP) < 0.01)
# bottom of the rear leg
body = fil(body, 2.0, lambda e: abs(e.Center().z - ZLEG) < 0.01)
# bottom of the back plate
body = fil(body, 1.2, lambda e: abs(e.Center().z) < 0.01)

# ---------------- forward towel hook, 8 mm rod ----------------
R    = 4.0        # rod radius
ZA   = 20.0       # hook arm centreline height
YS   = -1.0       # start of the arm (inside the back plate)
YBD  = -25.0      # where the bend starts
YL   = YBD - R    # -29, centreline of the up-turned lip
ZL   = ZA + R + 8.0   # 32, 12 mm above the arm centreline

mid = (YBD - R * 0.70711, ZA + R * (1.0 - 0.70711))

path = (
    cq.Workplane("YZ")
    .moveTo(YS, ZA)
    .lineTo(YBD, ZA)
    .threePointArc(mid, (YL, ZA + R))
    .lineTo(YL, ZL)
)

hook = cq.Workplane("XZ", origin=(0.0, YS, ZA)).circle(R).sweep(path)

# tapered boss where the rod meets the 3 mm plate
cone = (
    cq.Workplane("XZ", origin=(0.0, -4.0, ZA))
    .circle(6.5)
    .workplane(offset=8.0)
    .circle(R)
    .loft()
)

part = body.union(hook).union(cone)

# round off the tip of the lip
part = fil(part, 1.5, lambda e: abs(e.Center().z - ZL) < 0.01 and e.Center().y < -20.0)

result = part
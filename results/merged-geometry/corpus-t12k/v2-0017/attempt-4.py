import cadquery as cq

L, W, H, HN = 130.0, 50.0, 35.0, 5.0

# ---------------- main wedge body (X = 0..130, Y = -25..25, Z = 0..35) ----------------
body = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, HN), (0, H)])
    .close()
    .extrude(W / 2.0, both=True)
)

def pick(wp, pred):
    return [e for e in wp.edges().vals() if pred(e.Center())]

# fillet the two long sloped top edges
sloped = pick(body, lambda c: abs(c.x - 65.0) < 5.0 and abs(abs(c.y) - 25.0) < 0.5)
body = body.newObject(sloped).fillet(4.0)

# round the nose (front top) edge and the back top edge
nose = pick(body, lambda c: abs(c.x - L) < 0.5 and abs(c.z - HN) < 1.0 and abs(c.y) < 23.0)
body = body.newObject(nose).fillet(2.0)
back = pick(body, lambda c: abs(c.x) < 0.5 and abs(c.z - H) < 1.0 and abs(c.y) < 23.0)
body = body.newObject(back).fillet(3.0)

# ---------------- coin cavity: open underside, 25 mm deep ----------------
CAV_W = 38.0
cav = (
    cq.Workplane("XZ")
    .polyline([(6.0, 0.0), (6.0, 25.0), (24.0, 25.0), (49.0, 0.0)])
    .close()
    .extrude(CAV_W / 2.0, both=True)
)
body = body.cut(cav)

# ---------------- rubber-foot recess: 3 mm deep, front underside ----------------
REC_X0, REC_X1, REC_HW = 60.0, 122.0, 19.0
rec = (
    cq.Workplane("XY")
    .box(REC_X1 - REC_X0, 2 * REC_HW, 5.0, centered=(False, True, False))
    .translate((REC_X0, 0.0, -1.0))
)
body = body.cut(rec)

# texture: shallow criss-cross grooves in the recess floor (keying for the rubber pad)
tex = None
for x in [68.0, 76.0, 84.0, 92.0, 100.0, 108.0, 116.0]:
    g = (
        cq.Workplane("XY")
        .box(1.5, 2 * REC_HW, 0.9, centered=(True, True, False))
        .translate((x, 0.0, 2.2))
    )
    tex = g if tex is None else tex.union(g)
for y in [-12.0, -4.0, 4.0, 12.0]:
    g = (
        cq.Workplane("XY")
        .box(REC_X1 - REC_X0, 1.5, 0.9, centered=(True, True, False))
        .translate(0.5 * (REC_X0 + REC_X1), y, 2.2)
    )
    tex = tex.union(g)
clip = (
    cq.Workplane("XY")
    .box(REC_X1 - REC_X0, 2 * REC_HW, 3.0, centered=(False, True, False))
    .translate((REC_X0, 0.0, 2.0))
)
tex = tex.intersect(clip)
body = body.cut(tex)

result = body
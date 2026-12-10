import cadquery as cq

L, W, H, HN = 130.0, 50.0, 35.0, 5.0

# ---------------- main wedge body ----------------
body = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, HN), (0, H)])
    .close()
    .extrude(W, both=True)
)

def bsel(p0, p1):
    return cq.selectors.BoxSelector(p0, p1)

# fillet the two long sloped top edges (side face / top face)
for s in (1, -1):
    y0 = s * 25.0 - 0.25
    y1 = s * 25.0 + 0.25
    body = body.edges(bsel((-1.0, min(y0, y1), 4.4), (L + 1.0, max(y0, y1), 36.0))).fillet(4.0)

# round the nose (front top) edge and the back top edge
body = body.edges(bsel((129.0, -26.0, 3.0), (131.0, 26.0, 7.0))).fillet(2.0)
body = body.edges(bsel((-1.0, -26.0, 34.0), (1.0, 26.0, 36.0))).fillet(3.0)

# ---------------- coin cavity (open underside, 25 mm deep) ----------------
CAV_W = 38.0
cav = (
    cq.Workplane("XZ")
    .polyline([(6.0, 0.0), (6.0, 25.0), (24.0, 25.0), (49.0, 0.0)])
    .close()
    .extrude(CAV_W, both=True)
)
body = body.cut(cav)

# ---------------- rubber-foot recess, 3 mm deep, front underside ----------------
REC_X0, REC_X1 = 60.0, 122.0
REC_HW = 19.0
rec = (
    cq.Workplane("XY")
    .box(REC_X1 - REC_X0, 2 * REC_HW, 3.0, centered=(False, True, False))
    .translate((REC_X0, 0.0, 0.0))
)
body = body.cut(rec)

# texture: shallow criss-cross grooves in the floor of the recess (keying for rubber)
tex = None
for x in [68.0, 76.0, 84.0, 92.0, 100.0, 108.0, 116.0]:
    g = (
        cq.Workplane("XY")
        .box(1.5, 2 * REC_HW - 0.0, 0.9, centered=(True, True, False))
        .translate((x, 0.0, 2.2))
    )
    tex = g if tex is None else tex.union(g)
for y in [-12.0, -4.0, 4.0, 12.0]:
    g = (
        cq.Workplane("XY")
        .box(REC_X1 - REC_X0, 1.5, 0.9, centered=(True, True, False))
        .translate(((REC_X0 + REC_X1) / 2.0, y, 2.2))
    )
    tex = tex.union(g)
# keep grooves inside the recess footprint
clip = (
    cq.Workplane("XY")
    .box(REC_X1 - REC_X0 - 1.0, 2 * REC_HW - 1.0, 2.0, centered=(False, True, False))
    .translate((REC_X0 + 0.5, 0.0, 2.0))
)
tex = tex.intersect(clip)
body = body.cut(tex)

result = body
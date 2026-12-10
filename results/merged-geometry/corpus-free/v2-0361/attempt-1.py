import cadquery as cq

W = 60.0    # footprint side
H = 95.0    # overall height
T = 3.0     # wall thickness
B = 4.0     # base thickness
PT = 2.0    # partition thickness
R = 2.0     # top edge fillet radius

# ---- outer shell (open top) -------------------------------------------------
outer = cq.Workplane("XY").box(W, W, H, centered=(True, True, False))
cavity = (
    cq.Workplane("XY")
    .workplane(offset=B)
    .box(W - 2 * T, W - 2 * T, H - B, centered=(True, True, False))
)
cup = outer.cut(cavity)

# ---- 2 mm partition across the diagonal, corner to corner -------------------
# 80 mm long so each end is buried ~2 mm inside the 3 mm corner wall
partition = (
    cq.Workplane("XY")
    .workplane(offset=B)
    .rect(80.0, PT)
    .extrude(H - B)
    .rotate((0, 0, 0), (0, 0, 1), 45.0)
)
cup = cup.union(partition)


# ---- round the outer top rim -------------------------------------------------
class TopRimEdges(cq.selectors.Selector):
    def filter(self, objectList):
        keep = []
        for e in objectList:
            try:
                verts = e.Vertices()
            except Exception:
                continue
            if len(verts) < 2:
                continue
            ok = True
            for v in verts:
                if abs(v.Z - H) > 1e-6 or max(abs(v.X), abs(v.Y)) < 29.0:
                    ok = False
                    break
            if ok:
                keep.append(e)
        return keep


cup = cup.edges(TopRimEdges()).fillet(R)

result = cup
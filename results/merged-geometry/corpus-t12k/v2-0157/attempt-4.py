import cadquery as cq


class SlopedEdges(cq.selectors.Selector):
    def filter(self, objectList):
        out = []
        for e in objectList:
            d = e.tangentAt(0.5)
            if abs(d.x) > 0.1 and abs(d.z) > 0.1:
                out.append(e)
        return out


L = 95.0
W = 40.0
H = 30.0
T = 3.0

profile = (
    cq.Workplane("XZ")
    .polyline([(0.0, 0.0), (L, 0.0), (L, T), (0.0, H)])
    .close()
)
body = profile.extrude(W)
bb = body.val().BoundingBox()
body = body.translate((0.0, -(bb.ymin + bb.ymax) / 2.0, 0.0))
body = body.edges(SlopedEdges()).fillet(2.0)
print("AFTER SLOPED FILLET")
for v in body.val().Faces():
    b = v.BoundingBox()
    print("face", v.geomType(), b.xmin, b.xmax, b.zmin, b.zmax)
result = body
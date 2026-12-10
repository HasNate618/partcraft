import cadquery as cq

L, W, H, HN = 130.0, 50.0, 35.0, 5.0

body = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, HN), (0, H)])
    .close()
    .extrude(W, both=True)
)

info = "BBOX=" + str(body.val().BoundingBox().__dict__) + " EDGES=" + str(
    [(round(e.Center().x, 2), round(e.Center().y, 2), round(e.Center().z, 2), round(e.Length(), 2)) for e in body.edges().vals()]
)
raise ValueError(info)
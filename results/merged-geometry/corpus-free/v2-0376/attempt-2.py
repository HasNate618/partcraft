import cadquery as cq

R, H, BORE_R, BASE_H, HOLE_R = 40.0, 90.0, 37.0, 20.0, 5.0
FLANGE_W, FLANGE_TOP, FLANGE_TH = 5.0, 80.0, 4.0
FLANGE_BOT = FLANGE_TOP - FLANGE_TH

pts = [
    (HOLE_R, 0.0), (R, 0.0), (R, FLANGE_BOT),
    (R + FLANGE_W, FLANGE_BOT), (R + FLANGE_W, FLANGE_TOP),
    (R, FLANGE_TOP), (R, H), (BORE_R, H),
    (BORE_R, BASE_H), (HOLE_R, BASE_H),
]

body = cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0))

info = []
for e in body.val().Edges():
    c = e.Center()
    bb = e.BoundingBox()
    info.append("c=(%.2f,%.2f,%.2f) r=%.2f type=%s" % (c.x, c.y, c.z, (bb.xmax - bb.xmin) / 2.0, e.geomType()))
raise RuntimeError("EDGES: " + " | ".join(info))
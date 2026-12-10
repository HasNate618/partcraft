import cadquery as cq

OD, POCKET_D, HEIGHT, POCKET_DEPTH = 115.0, 95.0, 8.0, 3.5
FLOOR_H = HEIGHT - POCKET_DEPTH

pts = [
    (0.0, 0.0),
    (OD / 2, 0.0),
    (OD / 2, HEIGHT),
    (POCKET_D / 2, HEIGHT),
    (POCKET_D / 2, FLOOR_H),
    (0.0, FLOOR_H),
]

body = cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 0, 1))

info = []
for e in body.val().Edges():
    try:
        r = e.radius()
    except Exception:
        r = None
    info.append((e.geomType(), r, round(e.Center().z, 4)))

raise ValueError(repr(info))
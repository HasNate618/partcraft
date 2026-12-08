import cadquery as cq

body_r = 32.0
pts = [
    (0, 0), (body_r, 0),
    (body_r, 7), (32.5, 11), (body_r, 11),
    (body_r, 13), (33.25, 17), (body_r, 17),
    (body_r, 19), (34.0, 23), (body_r, 23),
    (body_r, 29), (31.0, 30), (0, 30),
]
body = cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 0, 1))
print("body solids:", len(body.val().Solids()), body.val().isValid())

fl = cq.Workplane("XY").box(90, 90, 5, centered=(True, True, False)).edges("|Z").fillet(4)
print("flange solids:", len(fl.val().Solids()), fl.val().isValid())

u = body.union(fl)
print("union solids:", len(u.val().Solids()), u.val().isValid())

u2 = u.cut(cq.Workplane("XY").workplane(offset=-1).circle(31.5).extrude(32))
print("bore solids:", len(u2.val().Solids()), u2.val().isValid())

h = 40.0
u3 = u2.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints([(h, h), (-h, h), (h, -h), (-h, -h)]).hole(4.2)
print("holes solids:", len(u3.val().Solids()), u3.val().isValid())

result = u3
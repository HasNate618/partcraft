import cadquery as cq

L, W, H, H_TIP = 160.0, 60.0, 45.0, 6.0
SLOPE = (H - H_TIP) / L

body = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, H_TIP), (0, H)])
    .close()
    .extrude(W / 2.0, both=True)
)

print("faces:", len(body.faces().vals()), "edges:", len(body.edges().vals()))
print(">Z faces:", len(body.faces(">Z").vals()))
print(">Z edges:", len(body.faces(">Z").edges().vals()))
for f in body.faces().vals():
    print("face n=", f.normalAt(), "c=", f.Center())
for e in body.edges().vals():
    print("edge tangent", e.tangentAt(0), "c", e.Center())

result = body
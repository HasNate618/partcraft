import cadquery as cq

L, W, H, T = 70.0, 30.0, 20.0, 3.0
body = cq.Workplane("XZ").polyline([(0, 0), (L, 0), (L, T), (0, H)]).close().extrude(W).translate((0, W / 2, 0))

# only the two vertical back corners
body = body.edges(lambda e: e.Center().x < 0.6 and abs(e.Center().y) > 14.0 and 2 < e.Center().z < 18).fillet(5.0)
result = body
bb = body.val().BoundingBox()
print("with corner fillets -> zmax", bb.zmax, "vol", body.val().Volume())
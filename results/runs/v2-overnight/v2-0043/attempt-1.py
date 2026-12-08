import cadquery as cq

# Door-mounted spice rack: 240 tall x 90 wide, six 38 mm pockets (2 columns x 3 rows),
# 25 mm deep with 2 mm lead-in chamfer, 4 x 4.5 mm countersunk screw holes on 60 mm centres.

W, H = 90.0, 240.0          # overall width and height
back_t = 5.0                # back plate thickness (sits flat against the door)
pocket_d = 38.0             # jar pocket diameter
pocket_depth = 25.0         # pocket depth
cham = 2.0                  # lead-in chamfer at pocket mouth

cols = [22.5, 67.5]                       # pocket column centres (x)
rows = [40.0, 120.0, 200.0]               # pocket row centres (z), 80 mm pitch
holes = [(15.0, 80.0), (75.0, 80.0),      # screw holes: 60 x 60 mm centres
         (15.0, 140.0), (75.0, 140.0)]    # placed in the open bands between pocket rows

# Back plate (y = 0..5, against the door) plus pocket body (y = 5..30)
back = cq.Workplane("XY").box(W, back_t, H, centered=False)
body = cq.Workplane("XY").box(W, pocket_depth, H, centered=False).translate((0, back_t, 0))
result = back.union(body)

# Six pockets, axis along Y, floor at the back-plate face
for cx in cols:
    for cz in rows:
        cyl = cq.Solid.makeCylinder(pocket_d / 2, pocket_depth + 1.0,
                                    cq.Vector(cx, back_t, cz), cq.Vector(0, 1, 0))
        result = result.cut(cyl)
        # 2 mm lead-in chamfer at the mouth (45 deg cone, extended past the face)
        cone = cq.Solid.makeCone(pocket_d / 2, pocket_d / 2 + cham + 0.5, cham + 0.5,
                                 cq.Vector(cx, back_t + pocket_depth - cham, cz),
                                 cq.Vector(0, 1, 0))
        result = result.cut(cone)

# Four countersunk screw holes through the back plate (head side faces the room)
for hx, hz in holes:
    thru = cq.Solid.makeCylinder(2.25, back_t + 2.0, cq.Vector(hx, -1.0, hz), cq.Vector(0, 1, 0))
    result = result.cut(thru)
    # 90 deg countersink to 9 mm dia at the front face of the back plate
    csk = cq.Solid.makeCone(5.0, 2.25, 2.75, cq.Vector(hx, back_t + 0.5, hz), cq.Vector(0, -1, 0))
    result = result.cut(csk)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)
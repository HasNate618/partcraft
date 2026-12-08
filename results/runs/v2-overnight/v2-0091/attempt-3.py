import cadquery as cq

# Clip-on walkie-talkie holder for a belt (<=48 mm wide, <=5 mm thick) or a rack rail.
# Print orientation: as modeled, sitting on the y = -50 plane (bottom of shelf on bed);
# all walls are vertical prisms along Y, so no supports are needed.
#
# Coordinate frame: X = width, Y = height (belt/rail slides along Y), Z = depth.
# Back plate occupies z = 0..4; belt channel protrudes behind (z = -5..0);
# radio cradle protrudes in front (z = 4..38).

def B(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))

# --- back plate: 70 wide x 100 tall x 4 thick ---
plate = B(-35, 35, -50, 50, 0, 4)

# --- belt / rail channel on the back ---
# two side walls, 48 mm clear width, 5 mm deep channel, open at top (y = 40)
wall_l = B(-27, -24, -50, 40, -5, 0)
wall_r = B(24, 27, -50, 40, -5, 0)
# bottom retaining lip: leaves a 3.5 mm slot so a 4 mm belt is held but can be pulled out
lip_back = B(-24, 24, -50, -44, -3.5, 0)

# --- radio cradle on the front ---
# shelf: 70 wide x 5 thick x 30 deep pocket floor
shelf = B(-35, 35, -50, -43, 4, 34)
# side walls: 60 mm clear width, 40 mm tall
side_l = B(-35, -30, -50, -10, 4, 34)
side_r = B(30, 35, -50, -10, 4, 34)
# front retaining lip, 10 mm tall, holds radio against pull-out
front_lip = B(-35, 35, -45, -35, 34, 38)

result = plate.union(wall_l).union(wall_r).union(lip_back)
result = result.union(shelf).union(side_l).union(side_r).union(front_lip)

# --- cuts ---
# thumb notch in the front lip (thumb reaches the radio to push it out)
notch = cq.Solid.makeCylinder(10, 20, cq.Vector(0, -32, 30), cq.Vector(0, 0, 1))
result = result.cut(cq.Workplane(obj=notch))

# drain / speaker holes in the shelf
for x in (-15, 15):
    d = cq.Solid.makeCylinder(2.5, 40, cq.Vector(x, -46.5, 0), cq.Vector(0, 0, 1))
    result = result.cut(cq.Workplane(obj=d))

# lanyard hole through the top of the back plate
lany = cq.Solid.makeCylinder(3, 10, cq.Vector(0, 44, -2), cq.Vector(0, 0, 1))
result = result.cut(cq.Workplane(obj=lany))

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)
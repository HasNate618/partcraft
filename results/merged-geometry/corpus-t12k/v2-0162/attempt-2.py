import cadquery as cq

W, H, D = 110.0, 180.0, 110.0
TB, TS, TW, HW = 8.0, 8.0, 4.0, 60.0
R, HD, HS = 6.0, 5.0, 140.0
ZTOP = TS + HW  # 68

# back plate: rounded-rectangle prism (6 mm corners in front view)
prof = cq.Sketch().rect(W, H).vertices().fillet(R)
plate = cq.Workplane("XZ").placeSketch(prof).extrude(-TB)
bb = plate.val().BoundingBox()
plate = plate.translate((-(bb.xmin + bb.xmax) / 2.0, -bb.ymin, -bb.zmin))

# base shelf
shelf = cq.Workplane("XY").box(W, D, TS).translate((0, D / 2.0, TS / 2.0))

# side walls
wallL = cq.Workplane("XY").box(TW, D, HW).translate((-(W - TW) / 2.0, D / 2.0, TS + HW / 2.0))
wallR = cq.Workplane("XY").box(TW, D, HW).translate(((W - TW) / 2.0, D / 2.0, TS + HW / 2.0))

body = plate.union(shelf).union(wallL).union(wallR)

# --- 6 mm rounds on the outer corners -------------------------------
def vert_front(e):
    c = e.Center()
    return (e.geomType() == "LINE" and abs(abs(c.x) - W / 2.0) < 0.3
            and abs(c.y - TB) < 0.3 and c.z > 100.0)

def wall_front_top(e):
    c = e.Center()
    return (e.geomType() == "LINE" and abs(c.y - D) < 0.3
            and abs(c.z - ZTOP) < 0.3 and abs(abs(c.x) - (W - TW) / 2.0) < 0.3)

body = body.edges().filter(vert_front).fillet(R)
body = body.edges().filter(wall_front_top).fillet(R)

# --- two 5 mm wall holes, 140 mm apart --------------------------------
holes = [cq.Solid.makeCylinder(HD / 2.0, 20.0, cq.Vector(0, -2.0, z), cq.Vector(0, 1, 0))
         for z in (20.0, 20.0 + HS)]
for h in holes:
    body = body.cut(h)

result = body
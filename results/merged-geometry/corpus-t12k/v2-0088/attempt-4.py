import cadquery as cq

# ------------------------------------------------------------------
# Hair-dryer wall hook
#   backplate 60 W x 90 H x 5 T (4 mm+ walls)
#   hook arm projects 55 mm from the plate front face
#   35 mm wide U-cradle: plate = rear wall, arm = floor, lip = front wall
#   20 mm cable notch in the lip, two 4 mm mounting holes
# Coordinates: back face of plate at y = 0, hook grows in +Y, Z up.
# ------------------------------------------------------------------

PLATE_W, PLATE_T, PLATE_H, R = 60.0, 5.0, 90.0, 6.0

# ---- backplate: rounded-corner slab built from overlapping prisms --
p1 = cq.Workplane("XY").box(PLATE_W, PLATE_T, PLATE_H - 2 * R)
p2 = cq.Workplane("XY").box(PLATE_W - 2 * R, PLATE_T, PLATE_H)
p3 = (cq.Workplane("XY")
      .pushPoints([(-(PLATE_W / 2 - R), PLATE_H / 2 - R),
                   ((PLATE_W / 2 - R), PLATE_H / 2 - R),
                   (-(PLATE_W / 2 - R), -(PLATE_H / 2 - R)),
                   ((PLATE_W / 2 - R), -(PLATE_H / 2 - R))])
      .circle(R).extrude(PLATE_T).translate((0, 0, -PLATE_T / 2)))
plate = p1.union(p2).union(p3).translate((0, PLATE_T / 2, PLATE_H / 2))

# ---- hook arm (cradle floor): 35 wide, projects to y = 60 ---------
arm = cq.Workplane("XY").box(35, 56, 6).translate((0, 32.0, 42.0))   # y 4..60, z 39..45

# ---- front lip (cradle front wall, 4 mm thick) -------------------
lip = cq.Workplane("XY").box(35, 4, 24).translate((0, 58.0, 56.0))   # y 56..60, z 44..68

# ---- gusset brace under the arm ---------------------------------
gusset = (cq.Workplane("YZ")
          .polyline([(3, 22), (30, 45), (3, 45)]).close()
          .extrude(24)).translate((-12, 0, 0))

body = plate.union(arm).union(lip).union(gusset)

# ---- 20 mm cable notch in the top of the lip ---------------------
notch = cq.Workplane("XY").box(20, 12, 14).translate((0, 58.0, 63.0))   # z 56..70
body = body.cut(notch)

# ---- two 4 mm mounting holes through the backplate ---------------
holes = (cq.Workplane("XZ")
         .pushPoints([(0, 12), (0, 78)])
         .circle(2.0)
         .extrude(10, both=True))
body = body.cut(holes)

# ---- soften the inner corner of the cradle -----------------------
def inner_corner(e):
    c = e.Center()
    return abs(c.y - 56.0) < 1e-6 and abs(c.z - 45.0) < 1e-6

sel = body.edges("|X").filterBy(inner_corner)
if sel.vals():
    body = sel.fillet(5.0)

result = body
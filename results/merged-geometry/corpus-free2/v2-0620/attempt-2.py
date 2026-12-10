import cadquery as cq

TROUGH_L = 310.0
INNER_R = 28.0
OUTER_R = 34.0
CZ = 36.0
TOP_Z = 26.0

outer = cq.Workplane("YZ").moveTo(0, CZ).circle(OUTER_R).extrude(TROUGH_L)
inner = cq.Workplane("YZ").moveTo(0, CZ).circle(INNER_R).extrude(TROUGH_L)
tube = outer.cut(inner)
cutter = cq.Workplane("XY").box(1200, 1200, 400).translate((0, 0, TOP_Z + 200))
tube = tube.cut(cutter)
print("tube bbox", tube.val().BoundingBox().xmin, tube.val().BoundingBox().xmax,
      tube.val().BoundingBox().ymin, tube.val().BoundingBox().ymax,
      tube.val().BoundingBox().zmin, tube.val().BoundingBox().zmax)

result = tube
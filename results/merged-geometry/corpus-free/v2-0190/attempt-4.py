import cadquery as cq
# 8 mm rod lying on the bed, axis along X at Z=4  (line contact with bed)
rod = cq.Workplane("YZ").circle(4).extrude(100).translate((-50, 0, 4))
# two parallel rods (multi-island layers)
rod2 = cq.Workplane("YZ").circle(4).extrude(100).translate((-50, 20, 4))
result = rod.union(rod2)
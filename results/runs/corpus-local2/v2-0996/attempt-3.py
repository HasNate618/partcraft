import math
import cadquery as cq

AF = 14.0        # across flats
H = 20.0         # height
BORE_D = 6.0     # through bore diameter
CH = 1.0         # chamfer on all edges

# circumradius of a hexagon given the across-flats dimension
R = AF / 2.0 / math.cos(math.radians(30.0))   # ~8.083 mm

# hexagonal prism, axis = Z, sitting on XY plane
part = cq.Workplane("XY").polygon(6, 2.0 * R).extrude(H)

# 6 mm through bore
bore = cq.Solid.makeCylinder(BORE_D / 2.0, H + 2.0, cq.Vector(0, 0, -1.0), cq.Vector(0, 0, 1.0))
part = part.cut(bore)

# 1 mm chamfer on every edge (outer hex rims, vertical corners, bore rims)
result = part.edges().chamfer(CH)
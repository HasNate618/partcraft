import cadquery as cq
import math

W = 92.0          # base footprint (square, rounded corners)
H = 58.0          # overall height
CR = 16.0         # corner radius
FLOOR = 9.0       # solid floor under the holes
RING_R = 27.0     # radius of the ring of pen holes
OUTER_D = 11.5    # pen / pencil hole diameter
CENTER_D = 17.0   # fat hole for markers or scissors
LEAD = 1.2        # countersink lead-in at each hole mouth

def hole_cutter(x, y, d):
    r = d / 2.0
    body = cq.Solid.makeCylinder(r, H - FLOOR + 1.0,
                                 cq.Vector(x, y, FLOOR), cq.Vector(0, 0, 1))
    lead = cq.Solid.makeCylinder(r + LEAD, LEAD + 1.0,
                                 cq.Vector(x, y, H - LEAD), cq.Vector(0, 0, 1))
    return body.fuse(lead)

base = (
    cq.Workplane("XY")
    .sketch()
    .rect(W, W)
    .vertices()
    .fillet(CR)
    .finalize()
    .extrude(H)
    .edges(">Z").fillet(3.5)
    .edges("<Z").fillet(2.0)
)

cutters = []
for i in range(6):
    a = math.radians(60.0 * i)
    cutters.append(hole_cutter(RING_R * math.cos(a), RING_R * math.sin(a), OUTER_D))
cutters.append(hole_cutter(0.0, 0.0, CENTER_D))

for c in cutters:
    base = base.cut(c)

result = base
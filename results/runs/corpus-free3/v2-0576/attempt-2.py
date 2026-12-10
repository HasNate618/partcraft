import cadquery as cq
import math

W = 240.0          # plate width  (X)
H = 180.0          # plate height (Z)
T = 5.0            # plate thickness (Y)
DEPTH = 30.0       # shelf projection in front of the plate
LIP = 15.0         # front lip height above the shelf floor
ANG = math.radians(15.0)
m = math.tan(ANG)

# ---- back plate: wall face at y=0, front face at y=5, z = 0..180 ----
plate = cq.Workplane("XY").box(W, T, H, centered=(True, False, False))

# ---- bottom shelf: 30 mm deep, floor tilted 15 deg (front edge lower),
#      front lip 15 mm tall, 5 mm thick, full width ----
rear_floor = 15.0                                   # floor height at the plate face
front_floor = rear_floor - (DEPTH - 5.0) * m         # floor height at front lip
lip_top = front_floor + LIP

pts = [
    (T - 2.0, 0.0),                                 # embedded in plate
    (T + DEPTH, 0.0),                               # front bottom corner
    (T + DEPTH, lip_top),                           # lip top, outside
    (T + DEPTH - 5.0, lip_top),                     # lip top, inside
    (T + DEPTH - 5.0, front_floor),                 # lip root on the floor
    (T - 2.0, rear_floor + 2.0 * m),                # floor extended into plate
]
shelf = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
)

result = plate.union(shelf)

# ---- two 4.5 mm screw holes, 180 mm apart, through the plate ----
holes = (
    cq.Workplane("XZ", origin=(0, 10, 0))
    .pushPoints([(-90.0, 150.0), (90.0, 150.0)])
    .circle(4.5 / 2.0)
    .extrude(20)
)
result = result.cut(holes)

# ---- root fillet where the tilted shelf floor meets the plate (print strength) ----
root = result.edges(
    cq.selectors.BoxSelector((0, T - 0.6, rear_floor - 1.0), (0.1, T + 0.6, rear_floor + 1.0))
)
# fall back to a nearest-edge pick if the box selector misses
if root.size() == 0:
    root = result.edges(cq.selectors.NearestToPointSelector((0, T, rear_floor)))
result = result.fillet(3.0, root)

# ---- break the sharp top edge of the front lip ----
lip_edges = result.edges(
    cq.selectors.BoxSelector((-W, T + DEPTH - 0.2, lip_top - 0.2),
                             (W, T + DEPTH + 0.2, lip_top + 0.2))
)
result = result.chamfer(1.0, None, lip_edges)

result = result.clean()
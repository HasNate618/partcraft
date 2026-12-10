import cadquery as cq
from cadquery import Vector

# ---------------- parameters (mm) ----------------
plate_w   = 35.0   # X width
plate_t   = 6.0    # Y thickness
plate_h   = 80.0   # Z height
hole_d    = 4.0
hole_pitch= 55.0
rod_r     = 3.0    # 6 mm rod section
hook_r    = 20.0   # hook bend radius
arm_z     = 15.0   # height at which the arm leaves the plate
arm_end   = 35.0   # straight forward reach (from plate front face)
ball_r    = 5.0    # 10 mm ball tip

# ---------------- back plate ----------------
plate = (
    cq.Workplane("XY")
    .box(plate_w, plate_t, plate_h)
    .translate((0, -plate_t / 2.0, 0))
)
plate = plate.edges().fillet(2.0)

# two 4 mm mounting holes, 55 mm apart, through the thickness
plate = plate.cut(
    cq.Workplane("XZ")
    .pushPoints([(0, hole_pitch / 2.0), (0, -hole_pitch / 2.0)])
    .circle(hole_d / 2.0)
    .extrude(20.0)
)

# ---------------- rod path ----------------
# start slightly inside the plate so the union is watertight
p0 = Vector(0, -4.0, arm_z)
p1 = Vector(0, arm_end, arm_z)
p2 = Vector(0, arm_end + hook_r, arm_z - hook_r)      # 180 deg apex, 20 mm radius
p3 = Vector(0, arm_end, arm_z - 2.0 * hook_r)
p4 = Vector(0, 15.0, arm_z - 2.0 * hook_r)            # tip end (ball centre)

path = cq.Wire.assembleEdges([
    cq.Edge.makeLine(p0, p1),
    cq.Edge.makeThreePointArc(p1, p2, p3),
    cq.Edge.makeLine(p3, p4),
])

prof_plane = cq.Plane(origin=p0, xDir=(1, 0, 0), normal=(0, 1, 0))
rod = (
    cq.Workplane(prof_plane)
    .circle(rod_r)
    .sweep(cq.Workplane().add(path), makeSolid=True, isFrenet=True)
)

# ball tip
ball = cq.Workplane().add(cq.Solid.makeSphere(ball_r, p4))

result = plate.union(rod).union(ball)

# blend the arm root into the plate face for strength
try:
    root = result.edges(cq.selectors.BoxSelector((-4.5, -0.4, 10.5), (4.5, 0.4, 19.5)))
    result = result.newObject([result.val().fillet(2.0, root.vals())])
except Exception:
    pass
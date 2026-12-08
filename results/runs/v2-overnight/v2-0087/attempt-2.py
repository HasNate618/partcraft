import cadquery as cq
import math

# Ceiling plate for projector mount hanging from a standard octagonal junction box.
# Assumed dimensions (mm):
#   Plate: 130 dia x 5 thick, chamfered edges
#   Junction-box screws: two 1/4-20 screws, standard octagon-box spacing ~89 mm apart,
#     accommodated by two radial slots (allow 30-110 mm spacing)
#   Central 22 mm cable pass-through with 30 mm counterbore for a cable grommet
#   Four 5.5 mm holes on a 70 mm bolt circle for the projector bracket / adjustable arm

plate_d = 130.0
plate_t = 5.0
cham = 1.0

cable_d = 22.0
grommet_cb_d = 30.0
grommet_cb_depth = 2.0

slot_len = 40.0   # overall slot length
slot_w = 7.0      # for M6 / 1/4-20 clearance
slot_cx = 38.0    # slot centre offset from plate centre (along X)

bolt_circle_d = 70.0
bolt_hole_d = 5.5

# Base disc with chamfered top and bottom rims
result = (
    cq.Workplane("XY")
    .circle(plate_d / 2)
    .extrude(plate_t)
    .edges("%CIRCLE")
    .chamfer(cham)
)

# Central cable pass-through + grommet counterbore (from top face)
result = (
    result.faces(">Z").workplane()
    .hole(cable_d)
)
result = (
    result.faces(">Z").workplane()
    .circle(grommet_cb_d / 2)
    .cutBlind(-grommet_cb_depth)
)

# Two radial slots for junction-box mounting screws
for sx in (slot_cx, -slot_cx):
    result = (
        result.faces(">Z").workplane(centerOption="CenterOfBoundBox")
        .center(sx, 0)
        .slot2D(slot_len, slot_w, 0)
        .cutThruAll()
    )

# Four bracket holes on 70 mm bolt circle, offset 45 deg to clear the slots
r = bolt_circle_d / 2
for ang in (45, 135, 225, 315):
    x = r * math.cos(math.radians(ang))
    y = r * math.sin(math.radians(ang))
    result = (
        result.faces(">Z").workplane(centerOption="CenterOfBoundBox")
        .center(x, y)
        .hole(bolt_hole_d)
    )

# Small chamfer on slot and hole tops for easier screw seating (top face edges only)
result = result.edges(
    cq.selectors.BoxSelector((-60, -60, plate_t - 0.1), (60, 60, plate_t + 0.1))
).chamfer(0.6)

print("valid:", result.val().isValid())
bb = result.val().BoundingBox()
print("bbox X: %.3f mm" % bb.xlen)
print("bbox Y: %.3f mm" % bb.ylen)
print("bbox Z: %.3f mm" % bb.zlen)
print("bbox min: (%.3f, %.3f, %.3f)" % (bb.xmin, bb.ymin, bb.zmin))
print("bbox max: (%.3f, %.3f, %.3f)" % (bb.xmax, bb.ymax, bb.zmax))
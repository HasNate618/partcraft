import cadquery as cq
from math import sin, cos, radians

# ---- installed frame: X across wall, Y out from wall, Z = broom handle axis
plate_w, plate_h, plate_t = 70.0, 90.0, 6.0
corner_r, screw_z = 9.0, 30.0
screw_d, csk_d, csk_a = 5.0, 10.0, 90.0

ri, ro = 12.0, 16.5          # bore radius (24mm handle) / outer radius
cy, arm_h = 38.0, 26.0       # clip centre distance from wall / arm height
a_i, a_o = 56.0, 31.0        # tip angles (inner / outer radius), right hand tip

# ---------------- wall plate ----------------
plate = (
    cq.Workplane("XY")
    .rect(plate_w, plate_h)
    .extrude(plate_t)
    .edges("|Z")
    .fillet(corner_r)
    .rotate((0, 0, 0), (1, 0, 0), -90)
)
plate = (
    plate.faces(">Y")
    .workplane()
    .pushPoints([(0, screw_z), (0, -screw_z)])
    .cskHole(screw_d, csk_d, csk_a)
)

# ---------------- snap-in clip ring ----------------
cpl = cq.Plane(origin=(0, cy, 0), xDir=(1, 0, 0), normal=(0, 0, 1))
ring = (
    cq.Workplane(cpl).circle(ro).extrude(arm_h / 2, both=True)
    .cut(cq.Workplane(cpl).circle(ri).extrude(arm_h, both=True))
)

# funnel-shaped mouth: end faces ramp the handle into the bore
Pi = (ri * sin(radians(a_i)), cy + ri * cos(radians(a_i)))
Po = (ro * sin(radians(a_o)), cy + ro * cos(radians(a_o)))
Er = (Po[0] + 3 * (Po[0] - Pi[0]), Po[1] + 3 * (Po[1] - Pi[1]))
pts = [Pi, Er, (40.0, 100.0), (-40.0, 100.0), (-Er[0], Er[1]), (-Pi[0], Pi[1])]
opening = (
    cq.Workplane("XY").polyline(pts).close()
    .extrude(60).translate((0, 0, -30))
)
ring = ring.cut(opening)

# ---------------- gusset web plate -> clip ----------------
web = (
    cq.Workplane("XY")
    .polyline([(-16.0, 2.0), (16.0, 2.0), (11.0, 26.5), (-11.0, 26.5)])
    .close()
    .extrude(arm_h / 2, both=True)
)

part = plate.union(web).union(ring).clean()

# print orientation: back plate flat on the bed, part grows upward
result = part.rotate((0, 0, 0), (1, 0, 0), 90)
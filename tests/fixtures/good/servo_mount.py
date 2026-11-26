import cadquery as cq

# Servo-mount fixture: base holes on Z, arm holes on X.
base = cq.Workplane("XY").box(48, 60, 4, centered=(True, True, False))
left = cq.Workplane("XY").box(4, 30, 30, centered=(True, True, False)).translate((-22, 0, 4))
right = cq.Workplane("XY").box(4, 30, 30, centered=(True, True, False)).translate((22, 0, 4))
part = base.union(left).union(right)

# Two base mounting holes, 50 mm apart on Y.
base_holes = (
    cq.Workplane("XY")
    .pushPoints([(0, -25), (0, 25)])
    .circle(1.7)
    .extrude(10)
)
# Coaxial arm holes, drilled left-to-right through both arms.
arm_hole = cq.Workplane("YZ").circle(1.7).extrude(60, both=True).translate((0, 0, 20))
result = part.cut(base_holes).cut(arm_hole)

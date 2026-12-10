import cadquery as cq
import math

# ---------------- back plate: 60 mm dia x 4 mm thick (wall face at Y=0, front face Y=4) ----------------
plate = cq.Workplane(obj=cq.Solid.makeCylinder(30.0, 4.0, cq.Vector(0, 0, 0), cq.Vector(0, 1, 0)))

# ---------------- hook bar: 7 mm dia, straight out 36 mm, 14.5 elbow, then upright ----------------
Rbar = 3.5
R = 14.5                 # elbow centreline radius
ys = 36.0                # end of straight run
z_top = 24.0             # top of the vertical run (centreline)
yc = ys + R              # centreline Y of the upright section (50.5)

run1 = cq.Solid.makeCylinder(Rbar, ys, cq.Vector(0, 0, 0), cq.Vector(0, 1, 0))

torus = cq.Solid.makeTorus(R, Rbar, cq.Vector(0, ys, R), cq.Vector(1, 0, 0))
qbox = cq.Solid.makeBox(24.0, 24.0, 24.5, cq.Vector(-12.0, ys, -10.0))   # keeps Y>=ys, Z<=R
elbow = torus.intersect(qbox)

run2 = cq.Solid.makeCylinder(Rbar, z_top - R, cq.Vector(0, yc, R), cq.Vector(0, 0, 1))

bar = cq.Workplane(obj=run1.fuse(elbow).fuse(run2).clean())

# ---------------- flattened tip: 15 mm wide x 5 mm thick paddle ----------------
paddle = (
    cq.Workplane("XZ")
    .moveTo(-7.5, 14.0)
    .lineTo(-7.5, 18.5)
    .threePointArc((0.0, 26.0), (7.5, 18.5))
    .lineTo(7.5, 14.0)
    .close()
    .extrude(5.0, both=True)
    .translate((0.0, yc, 0.0))
)

body = plate.union(bar).union(paddle).clean()

# ---------------- two 4 mm screw holes through the plate ----------------
body = body.cut(
    cq.Workplane("XZ")
    .pushPoints([(0.0, 17.0), (0.0, -17.0)])
    .circle(2.0)
    .extrude(3.0, both=True)
)

result = body.val()
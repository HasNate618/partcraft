import cadquery as cq
import math

# ---------------- back plate: 60 mm dia x 4 mm thick, faces the wall (Y=0..4) ----------------
plate = cq.Workplane(obj=cq.Solid.makeCylinder(30.0, 4.0, cq.Vector(0, 0, 0), cq.Vector(0, 1, 0)))

# ---------------- hook bar: 7 mm dia bar, sweeps out +Y then curves up +Z ----------------
R = 14.5           # elbow radius (centreline)
ys = 36.0          # end of straight run
z_end = 24.0       # top of the vertical run
midpt = (ys + R - R * math.cos(math.pi / 4.0), R - R * math.sin(math.pi / 4.0))
path = (
    cq.Workplane("YZ")
    .moveTo(0.0, 0.0)
    .lineTo(ys, 0.0)
    .threePointArc(midpt, (ys + R, R))
    .lineTo(ys + R, z_end)
    .wire()
)
bar = cq.Workplane("XZ").circle(3.5).sweep(path, makeSolid=True, isFrenet=True)

# ---------------- flattened tip: 15 mm wide x 5 mm thick paddle ----------------
paddle = (
    cq.Workplane("XZ")
    .moveTo(-7.5, 14.0)
    .lineTo(-7.5, 18.5)
    .threePointArc((0.0, 26.0), (7.5, 18.5))
    .lineTo(7.5, 14.0)
    .close()
    .extrude(5.0, both=True)
    .translate((0.0, ys + R, 0.0))
)

hook = bar.union(paddle)
body = plate.union(hook).clean()

# ---------------- two 4 mm screw holes through the plate ----------------
body = body.cut(
    cq.Workplane("XZ")
    .pushPoints([(0.0, 17.0), (0.0, -17.0)])
    .circle(2.0)
    .extrude(3.0, both=True)
)

result = body.val()
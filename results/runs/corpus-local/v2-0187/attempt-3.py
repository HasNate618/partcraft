import cadquery as cq

# ---------------- wall plate ----------------
# 30 wide (X), 60 tall (Z), 5 thick (Y), back face on y=0
plate = cq.Workplane("XY").box(30, 5, 60, centered=(True, False, True))

# two 4 mm dia mounting holes, 40 mm apart (z = +/-20), through the thickness
for zc in (-20.0, 20.0):
    drill = cq.Solid.makeCylinder(2.0, 20.0, cq.Vector(0, -5, zc), cq.Vector(0, 1, 0))
    plate = plate.cut(cq.Workplane(obj=drill))

# ---------------- arm + hook (6 mm rod) ----------------
# path in the YZ plane: straight arm along +Y to y=45, then a 195 deg arc
# of R25 (hook reaches y=70, top of hook at z=50)
tip_y, tip_z = 38.5295, 49.1481
path = (cq.Workplane("YZ")
        .moveTo(1.0, 0.0)
        .lineTo(45.0, 0.0)
        .threePointArc((70.0, 25.0), (tip_y, tip_z))
        .wire())

# 6 mm rod section swept along the path (profile perpendicular at path start)
prof = cq.Workplane("XZ", origin=(0, 1.0, 0.0)).circle(3.0)
rod = prof.sweep(path)

# 12 mm diameter ball tip
ball = cq.Workplane("XY").sphere(6.0).translate((0, tip_y, tip_z))

hook = plate.union(rod).union(ball)


# 3 mm base fillet where the rod meets the plate front face
class BaseEdge(cq.selectors.Selector):
    def filter(self, objectList):
        keep = []
        for e in objectList:
            if e.geomType() != "CIRCLE":
                continue
            c = e.Center()
            if abs(c.y - 5.0) < 1e-3 and abs(c.x) < 1e-3 and abs(c.z) < 1e-3:
                keep.append(e)
        return keep


_n = len(hook.edges(BaseEdge()).vals())
_vol0 = hook.val().Volume()
hook = hook.edges(BaseEdge()).fillet(3.0)
_vol1 = hook.val().Volume()
assert _n == 1 and abs(_vol1 - _vol0) > 1.0, "fillet not applied: %s edges, dV=%s" % (_n, _vol1 - _vol0)

result = hook.val()
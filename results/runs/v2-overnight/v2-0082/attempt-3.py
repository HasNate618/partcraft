import cadquery as cq

H = 90.0; D = 70.0; T = 8.0; FW = 10.0; AW = 25.0; RIB = 6.0
arm_t = 8.0; flange_h = H - arm_t

flange = cq.Workplane("XY").box(FW, flange_h, T, centered=(False, False, True))
web = (cq.Workplane("XY")
       .polyline([(FW, 0), (FW, flange_h), (D, flange_h)])
       .close().extrude(T).translate((0, 0, -T / 2)))
arm = (cq.Workplane("XY")
       .box(D, arm_t, AW, centered=(False, False, True))
       .translate((0, flange_h, 0)))
rib = (cq.Workplane("XY")
       .polyline([(FW, flange_h), (FW, flange_h - 42), (FW + 45, flange_h)])
       .close().extrude(RIB).translate((0, 0, T / 2)))
result = flange.union(web).union(arm).union(rib)
for xh in (D / 2 - 20, D / 2 + 20):
    cyl = cq.Solid.makeCylinder(2.5, arm_t + 10,
                                cq.Vector(xh, flange_h - 5, 0), cq.Vector(0, 1, 0))
    result = result.cut(cq.Workplane(obj=cyl))

cand = [e for e in result.edges().vals()
        if abs(e.Center().x - FW) < 0.6 and abs(e.Center().y - flange_h) < 0.6]
raise ValueError("n=%d " % len(cand) + "; ".join(
    "(%.2f,%.2f,%.2f,L%.2f)" % (e.Center().x, e.Center().y, e.Center().z, e.Length())
    for e in cand))
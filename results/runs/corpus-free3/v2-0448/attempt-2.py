import cadquery as cq

W = 320.0
D = 240.0
HF = 12.0
HB = 110.0
WALL = 5.0
LIP_H = 60.0
LIP_T = 8.0
F = 4.0

def ztop(y):
    return HF + (HB - HF) * y / D

# ---------------- main wedge body ----------------
body_solid = (
    cq.Workplane("YZ")
    .polyline([(0, 0), (D, 0), (D, HB), (0, HF)])
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
    .val()
)

# fillet every edge except the four lying in the bottom plane (print-bed rim)
edges = [e for e in body_solid.Edges() if e.BoundingBox().zmax > 0.5]
body = cq.Workplane("XY").add(body_solid).newObject(edges).fillet(F)

# hollow it out, open underside for airflow
body = body.faces("<Z").shell(-WALL)

# ---------------- tall front lip ----------------
lip_solid = cq.Workplane("XY").box(W, LIP_T, LIP_H, centered=(True, False, False)).val()
# fillet the four vertical corner edges first, then the top face edges
vert = [e for e in lip_solid.Edges() if e.BoundingBox().zmin < 1.0]
lip = cq.Workplane("XY").add(lip_solid).newObject(vert).fillet(F)
top_e = [e for e in lip.val().Edges() if e.BoundingBox().zmin > LIP_H - 1.0]
lip = lip.newObject(top_e).fillet(F)

result = body.union(lip)

# ---------------- five ventilation slots ----------------
for xc in (-128.0, -64.0, 0.0, 64.0, 128.0):
    cutter = (
        cq.Workplane("XY")
        .box(8.0, 30.0, HB + 40.0, centered=(True, True, False))
        .translate((xc, 120.0, -5.0))
    )
    result = result.cut(cutter)

result = result.clean()
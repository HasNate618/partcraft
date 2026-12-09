import cadquery as cq

T, H, D, W, LIP_H, GL, GT = 6.0, 150.0, 130.0, 130.0, 15.0, 20.0, 12.0

base = cq.Workplane("XY").box(D, W, T, centered=False)
wall = cq.Workplane("XY").box(T, W, H, centered=False)
lip = (cq.Workplane("XY").box(T, W, T + LIP_H, centered=False)
       .translate((D - T, 0, 0)))
gusset = (cq.Workplane("XZ")
          .moveTo(T, T).lineTo(T + GL, T).lineTo(T, T + GL).close()
          .extrude(GT)
          .translate((0, (W + GT) / 2.0, 0)))

body = base.union(wall).union(lip).union(gusset)

result = body
try:
    result = body.fillet(3.0, body.edges().vals())
except Exception:
    result = body
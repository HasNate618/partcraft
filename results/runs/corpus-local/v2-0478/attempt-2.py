import cadquery as cq

T, H, D, W, LIP_H = 6.0, 150.0, 130.0, 130.0, 15.0

base = cq.Workplane("XY").box(D, W, T, centered=False)
wall = cq.Workplane("XY").box(T, W, H, centered=False)
lip = (cq.Workplane("XY").box(T, W, T + LIP_H, centered=False)
       .translate((D - T, 0, 0)))

body = base.union(wall).union(lip)

result = body
try:
    result = body.fillet(3.0, body.edges().vals())
except Exception as e:
    result = body
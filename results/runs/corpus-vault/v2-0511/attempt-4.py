import cadquery as cq

W, D, H = 200.0, 180.0, 115.0
T, TOP_T = 10.0, 12.0
SHELF_Z, SHELF_T = 52.0, 10.0
R = 8.0
CAV_H = H - TOP_T
IN_W = W - 2.0 * T

body = (cq.Workplane("XY")
        .box(W, D, H, centered=(True, True, False))
        .edges("|Z").fillet(R))
body = body.cut(cq.Workplane("XY")
                .box(IN_W, D + 2.0, CAV_H, centered=(True, True, False)))
shelf = (cq.Workplane("XY", origin=(0, 0, SHELF_Z))
         .box(IN_W + 2.0, D, SHELF_T, centered=(True, True, False)))
body = body.union(shelf)
divider = cq.Workplane("XY").box(T, D, CAV_H, centered=(True, True, False))
body = body.union(divider)
result = body.clean()
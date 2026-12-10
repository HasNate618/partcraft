import cadquery as cq
import math

W, D, H = 150.0, 100.0, 110.0
wall = 4.0
base_t = 4.0
lip_h = 16.0
b0 = 16.0          # where the 70 deg back face meets the base top

# ---- base plate (150 x 100 x 4), front edge at y = 0
base = cq.Workplane("XY").box(W, D, base_t, centered=(True, False, False))

# ---- front lip: 4 mm thick, 16 mm above the base top (merged into the base)
lip = cq.Workplane("XY").box(W, wall, base_t + lip_h, centered=(True, False, False))

# ---- back unit built in a local frame: yl = plate normal, zl = up the 70 deg slope
zl_lo, zl_hi = -20.0, 130.0
panel = (cq.Workplane("XY")
         .box(W, wall, zl_hi - zl_lo, centered=(True, False, False))
         .translate((0, 0, zl_lo)))
boss = (cq.Workplane("XY")
        .box(14.0, 10.0, zl_hi - zl_lo, centered=(True, False, False))
        .translate((0, wall, zl_lo)))
ch_lo = 8.0
chan = (cq.Workplane("XY")
        .box(8.0, 12.0, zl_hi - ch_lo, centered=(True, False, False))
        .translate((0, 8.0, ch_lo)))

back = panel.union(boss).cut(chan)
back = back.rotate((0, 0, 0), (1, 0, 0), -20.0).translate((0, b0, base_t))

# ---- clip top flat at z = 110 and bottom at the bed
clip = cq.Workplane("XY").box(400, 400, 110.0).translate((0, 100, 55.0))
back = back.intersect(clip)

result = base.union(lip).union(back)

# soften the lip's top edges
lip_edges = result.edges("|X").filter(
    lambda e: abs(e.Center().z - 20.0) < 0.4 and (-0.1 < e.Center().y < 4.1))
result = result.fillet(1.2, edgeList=lip_edges)

# round over the top-rear corner of the back panel
top_edges = result.edges("|X").filter(
    lambda e: abs(e.Center().z - 110.0) < 0.4 and e.Center().y > 60.0)
result = result.fillet(2.0, top_edges)
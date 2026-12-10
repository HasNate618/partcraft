import cadquery as cq
from cadquery import selectors as sel

# ---------------- base plate: 100 wide x 110 deep x 4 thick ----------------
base = (cq.Workplane("XY")
        .box(100, 110, 4, centered=(True, True, False))   # X -50..50, Y -55..55, Z 0..4
        .translate((0, 55, 0))                            # Y 0 (back) .. 110 (front)
        .edges("|Z").fillet(6.0))

# ---------------- bottom lip: 20 tall, 4 thick, at the front edge ----------------
lip = (cq.Workplane("XY")
       .box(100, 4, 20, centered=(True, True, False))
       .translate((0, 108, 4)))                           # Y 106..110, Z 4..24
lip = (lip.edges("|Z")
          .edges(sel.BoxSelector((-60, 109, 3), (60, 112, 26)))
          .fillet(6.0))                                   # match base corners

body = base.union(lip)

# soften the top of the lip
body = body.faces(">Z").edges().fillet(1.5)

# concave fillet where the lip meets the base (inside of the cradle)
body = body.edges(sel.BoxSelector((-51, 105.4, 3.4), (51, 106.6, 4.6))).fillet(2.0)

# ---------------- back plate 200 long x 4 thick, + two 15 wide side grips ----------------
plate = cq.Workplane("XY").box(100, 4, 200, centered=(True, True, False))
gripL = (cq.Workplane("XY").box(15, 4, 200, centered=(True, True, False))
         .translate((-42.5, 4, 0)))
gripR = (cq.Workplane("XY").box(15, 4, 200, centered=(True, True, False))
         .translate((42.5, 4, 0)))
panel = plate.union(gripL).union(gripR)
panel = panel.rotate((0, 0, 0), (1, 0, 0), 10.0)          # 80 deg from base = 10 deg from vertical
panel = panel.translate((0, 86.0912, 1.9580))             # grips' front face at y=92 @ base top

body = body.union(panel)

# fillet where the panel front face meets the base top surface
body = body.edges(sel.BoxSelector((-36, 85.0, 3.5), (36, 90.0, 4.6))).fillet(1.5)

result = body
import cadquery as cq
from cadquery import selectors as sel

# ---------------- base (100 x 110 x 4) + front lip (20 tall, 4 thick) as one profile ----------------
profile = cq.Workplane("YZ").polyline(
    [(0, 0), (110, 0), (110, 24), (106, 24), (106, 4), (0, 4)]
).close()
body = profile.extrude(50, both=True)          # X -50 .. 50

# round the four outer plan corners (R6), one edge at a time
for pt in [(-50, 0, 2), (50, 0, 2), (-50, 110, 12), (50, 110, 12)]:
    body = body.edges(sel.NearestToPointSelector(pt)).fillet(6.0)

# soften the top of the lip
body = body.faces(">Z").edges().fillet(1.5)

# concave fillet where the lip meets the base (inside of the cradle)
body = body.edges(sel.NearestToPointSelector((0, 106, 4))).fillet(2.0)

# ---------------- back plate 200 long x 4 thick, 80 deg, with 15 wide side grips ----------------
plate = cq.Workplane("XY").box(100, 4, 200, centered=(True, True, False))
gripL = (cq.Workplane("XY").box(15, 4, 200, centered=(True, True, False))
         .translate((-42.5, 4, 0)))
gripR = (cq.Workplane("XY").box(15, 4, 200, centered=(True, True, False))
         .translate((42.5, 4, 0)))
panel = plate.union(gripL).union(gripR)
panel = panel.rotate((0, 0, 0), (1, 0, 0), 10.0)      # 10 deg back from vertical
panel = panel.translate((0, 86.0912, 1.9580))         # grip faces at y=92 at base top

body = body.union(panel)

# fillet where the panel front face meets the base top surface
body = body.edges(sel.NearestToPointSelector((0, 87.76, 4))).fillet(1.5)

result = body
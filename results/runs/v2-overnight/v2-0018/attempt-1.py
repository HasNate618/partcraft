import cadquery as cq

# Pen cup with an upright sticky-note slot.
# Overall: 100 (L, X) x 92 (W, Y) x 100 (H) mm, 4 mm walls and floor.
# Pen compartment: 66 mm diameter round bore (holds pens/pencils/scissors).
# Sticky-note bay: 84 x 22 mm slot at the other end — fits a 76 mm square
# stack of Post-it style notes standing upright, ~20 mm thick stack + clearance.

L, W, H = 100.0, 92.0, 100.0
wall = 4.0
floor = 4.0
bore_d = 66.0          # pen compartment diameter
slot_x, slot_y = 22.0, 84.0   # sticky-note slot thickness x length

# Outer body with rounded vertical corners
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
body = body.edges("|Z").fillet(10.0)

# Round pen bore (centered toward the -X end)
bore = (
    cq.Workplane("XY")
    .circle(bore_d / 2.0)
    .extrude(H)
    .translate((-13.0, 0.0, floor))
)

# Rectangular sticky-note slot (toward the +X end, full inner width)
slot = (
    cq.Workplane("XY")
    .box(slot_x, slot_y, H, centered=(True, True, False))
    .translate((35.0, 0.0, floor))
)

result = body.cut(bore).cut(slot)

# Small chamfer on the top rim edges for a finished look (0.8 mm)
result = result.edges(">Z").chamfer(0.8)
import cadquery as cq

# Simple solid coat hanger for a light jacket / hoodie.
# Printed flat on the bed, 8 mm thick.
# Overall: ~420 mm wide shoulders, ~130 mm tall body, hook rises ~67 mm above apex.

T = 8.0        # print thickness (mm)
W = 210.0      # half shoulder width (mm)
SHOULDER_DROP = 100.0   # vertical drop of shoulder slope (mm)
BAR_H = 30.0   # height of the bottom end bar zone (mm)

# Outer body: triangular shoulders + bottom bar across the ends
body = (
    cq.Workplane("XY")
    .polyline([
        (0, 10),                 # apex
        (W, 10 - SHOULDER_DROP), # right shoulder tip
        (W, 10 - SHOULDER_DROP - BAR_H),
        (-W, 10 - SHOULDER_DROP - BAR_H),
        (-W, 10 - SHOULDER_DROP), # left shoulder tip
    ])
    .close()
    .extrude(T)
)

# Inner cutout between shoulders and bottom bar (keeps ~25 mm shoulder web, ~12 mm bar)
inner = (
    cq.Workplane("XY")
    .polyline([(0, -25), (188, -118), (-188, -118)])
    .close()
    .extrude(T)
)
body = body.cut(inner)

# Hook: ring centered above the apex, opening facing right
hook = (
    cq.Workplane("XY")
    .center(0, 45)
    .circle(22)
    .circle(11)
    .extrude(T)
)
# slot so a rail/rod can slide into the hook
slot = cq.Workplane("XY").moveTo(14, 45).rect(32, 12).extrude(T)
hook = hook.cut(slot)

# Stem connecting hook to the body apex
stem = cq.Workplane("XY").moveTo(0, 20).rect(12, 50).extrude(T)

result = body.union(hook).union(stem)

# Light rounding of the outer vertical corners only (skip tangent hook edges)
result = result.edges("|Z").fillet(2.0)
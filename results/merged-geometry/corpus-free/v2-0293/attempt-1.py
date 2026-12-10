import cadquery as cq

W, D, H = 140.0, 60.0, 100.0
WALL, FLOOR = 2.5, 3.0

# Outer body
outer = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))

# Inner cavity: walls 2.5, floor 3, open at the top
cavity = (
    cq.Workplane("XY")
    .box(W - 2 * WALL, D - 2 * WALL, H, centered=(True, True, False))
    .translate((0, 0, FLOOR))
)
body = outer.cut(cavity)

# Six 6 mm wide slots, 70 mm deep from the top edge, at 20 mm pitch,
# running fully across the depth so they notch both long walls.
pitch, slot_w, slot_depth = 20.0, 6.0, 70.0
centers = [(i - 2.5) * pitch for i in range(6)]  # -50 .. +50, centred on the part

slots = None
for cx in centers:
    s = (
        cq.Workplane("XY")
        .box(slot_w, D + 2.0, slot_depth + 1.0, centered=(True, True, False))
        .translate((cx, 0, H - slot_depth))
    )
    slots = s if slots is None else slots.union(s)

result = body.cut(slots)
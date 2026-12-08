import cadquery as cq

# Tapered self-locking hull plug, all dimensions in mm.
# Tapered body: 25 mm long, 19 mm dia at head end -> 14 mm dia at tip.
# Flange head: 22 mm dia, 4 mm thick, at the head end (total length 29 mm).
# Screwdriver slot: 12 mm long x 5 mm wide, cut across the flange face.
# Tip edge radiused 3 mm so the plug seats into a 16 mm hole.

body_len = 25.0
head_dia = 19.0
tip_dia = 14.0
flange_dia = 22.0
flange_thk = 4.0
slot_len = 12.0
slot_wid = 5.0
tip_fillet = 3.0

# Tapered body from z = 4 (head end) to z = 29 (tip)
body = (
    cq.Workplane("XY")
    .workplane(offset=flange_thk)
    .circle(head_dia / 2.0)
    .workplane(offset=body_len)
    .circle(tip_dia / 2.0)
    .loft()
)

# Radius the tip edge 3 mm so it seats into the 16 mm hole
body = body.edges(">Z").fillet(tip_fillet)

# Flange head: 22 mm dia, 4 mm thick, from z = 0 to z = 4
flange = cq.Workplane("XY").circle(flange_dia / 2.0).extrude(flange_thk)

result = body.union(flange)

# Screwdriver slot across the head: 12 mm long, 5 mm wide, through the flange
slot = (
    cq.Workplane("XY")
    .box(slot_len, slot_wid, flange_thk + 2.0, centered=(True, True, False))
    .translate((0, 0, -1.0))
)
result = result.cut(slot)

print(result.val().isValid())
print(result.val().BoundingBox().zlen)
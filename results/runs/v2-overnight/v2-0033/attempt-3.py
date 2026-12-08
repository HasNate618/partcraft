import cadquery as cq
import math

# Low-profile kitchen phone dock — all dimensions in mm
# Base plate 100 x 75 x 10 with rounded corners
# Backrest leans back 20 deg from vertical (shallow viewing angle)
# Phone slot 85 long x 9 wide x 6 deep holds the phone's bottom edge
# Cable pass-through 16 x 12 cuts vertically through the base under the slot

base_w, base_d, base_t = 100.0, 75.0, 10.0
slot_len, slot_w, slot_depth = 85.0, 9.0, 6.0
slot_y = 46.0            # slot centreline, measured from front edge
cable_w, cable_d = 16.0, 12.0
lean_deg = 20.0
back_h, back_t = 60.0, 8.0

# Base plate with rounded vertical corners
base = (cq.Workplane("XY")
        .box(base_w, base_d, base_t, centered=(True, False, False))
        .edges("|Z").fillet(6.0))

# Leaning backrest, bottom embedded into the base for a solid union
back = (cq.Workplane("XY")
        .box(base_w, back_t, back_h, centered=(True, True, False))
        .rotate((0, 0, 0), (1, 0, 0), -lean_deg)
        .translate((0, 52.0, base_t - 2.0)))

result = base.union(back)

# Phone slot cut into the top of the base
result = result.cut(
    cq.Workplane("XY")
    .box(slot_len, slot_w, slot_depth + 2.0, centered=(True, True, False))
    .translate((0, slot_y, base_t - slot_depth)))

# Vertical cable pass-through under the slot so the charging cable stays put.
# Shifted 1.5 mm forward so its front edge sits 3 mm ahead of the slot's front
# wall, leaving a thick front lip that survives the lead-in chamfer.
result = result.cut(
    cq.Workplane("XY")
    .box(cable_w, cable_d, base_t + 4.0, centered=(True, True, False))
    .translate((0, slot_y - 1.5, -2.0)))

# Small lead-in chamfer on the slot's front lip to guide the phone in
result = result.edges(
    cq.selectors.BoxSelector((-slot_len/2 - 1, slot_y - slot_w/2 - 0.5, base_t - 0.5),
                             (slot_len/2 + 1, slot_y - slot_w/2 + 0.5, base_t + 0.5))
).chamfer(1.5)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)
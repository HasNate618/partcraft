import cadquery as cq

# Slim phone stand / bookend, all dimensions in mm.
# Base plate sits on the shelf; tall thin fin at the back wedges between
# paperbacks; phone rests in a channel near the front and leans back
# against the fin's front face at ~25 deg from vertical, screen facing you.
# A front lip stops the phone sliding forward; a slot low in the fin lets
# the charging cable pass through.

base_w = 130.0   # width across the shelf
base_d = 75.0    # depth front-to-back
base_t = 6.0     # base plate thickness
fin_t  = 8.0     # bookend fin thickness (slim)
fin_h  = 150.0   # fin height above the base -> wedges between books
lip_t  = 6.0     # front lip thickness
lip_h  = 14.0    # front lip height above base
slot_w = 10.0    # phone channel width (fits phone with a case)
slot_d = 3.0     # phone channel depth into the base
slot_y0 = 12.0   # channel front edge (y)
slot_len = 96.0  # channel length in x

# Base plate: x -65..65, y 0..75, z 0..6
base = cq.Workplane("XY").box(base_w, base_d, base_t, centered=(True, False, False))

# Bookend fin at the back: y 67..75, z 6..156
fin = (
    cq.Workplane("XY")
    .box(base_w, fin_t, fin_h, centered=(True, False, False))
    .translate((0, base_d - fin_t, base_t))
)

# Front retaining lip: y 0..6, z 6..20
lip = (
    cq.Workplane("XY")
    .box(base_w, lip_t, lip_h, centered=(True, False, False))
    .translate((0, 0, base_t))
)

result = base.union(fin).union(lip)

# Phone channel cut into the base top, centred in x
channel = (
    cq.Workplane("XY")
    .box(slot_len, slot_w, slot_d + 1, centered=(True, False, False))
    .translate((0, slot_y0, base_t - slot_d))
)
result = result.cut(channel)

# Charging-cable slot through the fin, low down behind the phone
cable = (
    cq.Workplane("XY")
    .box(26, fin_t + 4, 14)
    .translate((0, base_d - fin_t / 2.0, 19))
)
result = result.cut(cable)

# Soften the fin's top edges
result = result.edges(">Z").chamfer(2.0)

print(result.val().isValid())
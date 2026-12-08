import cadquery as cq

# Eight-slot cable comb for a modular PSU
# Comb body: 60 mm long x 14 mm wide, overall height 10 mm
# (2 mm base flange + 8 mm comb body on top)
# 8 round slots, 4.2 mm dia, on 7 mm centres, cut fully through
# 0.8 mm lead-in chamfer on the top edge of every slot
# Flange widened to 22 mm so two 3.4 mm screw holes clear the body

L = 60.0          # comb length
W = 14.0          # comb body width
H = 10.0          # overall height
flange_t = 2.0    # base flange thickness
flange_w = 22.0   # flange width (wider than body for screw tabs)
body_h = H - flange_t

n_slots = 8
pitch = 7.0
slot_d = 4.2
cham = 0.8
screw_d = 3.4

# Base flange
result = cq.Workplane("XY").box(L, flange_w, flange_t, centered=(True, True, False))

# Comb body on top of the flange
body = cq.Workplane("XY").workplane(offset=flange_t).box(L, W, body_h, centered=(True, True, False))
result = result.union(body)

# Eight through slots on 7 mm centres, centred along the length
xs = [(i - (n_slots - 1) / 2.0) * pitch for i in range(n_slots)]
result = (
    result.faces(">Z").workplane()
    .pushPoints([(x, 0.0) for x in xs])
    .hole(slot_d)
)

# 0.8 mm lead-in chamfer on the top circular edge of each slot
slot_edges = []
for e in result.edges().vals():
    if e.geomType() == "CIRCLE":
        c = e.Center()
        if abs(c.z - H) < 1e-6 and abs(e.radius() - slot_d / 2.0) < 1e-6:
            slot_edges.append(e)
result = result.newObject(slot_edges).chamfer(cham)

# Two 3.4 mm screw holes through the flange tabs, clear of the body
for sx in (-25.0, 25.0):
    cyl = cq.Workplane("XY").center(sx, 9.0).circle(screw_d / 2.0).extrude(flange_t)
    result = result.cut(cyl)

print("valid:", result.val().isValid())
bb = result.val().BoundingBox()
print("bbox: %.2f x %.2f x %.2f mm" % (bb.xlen, bb.ylen, bb.zlen))
print("x: %.2f..%.2f  y: %.2f..%.2f  z: %.2f..%.2f" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
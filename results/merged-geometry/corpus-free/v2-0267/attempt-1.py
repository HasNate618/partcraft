import cadquery as cq

L, W, H = 110.0, 70.0, 30.0
wall = 2.5
base_t = 4.0
r_out = 8.0
r_in = r_out - wall

# ---- outer shell ----
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
body = body.edges("|Z").fillet(r_out)
body = body.edges("<Z").fillet(2.0)

# ---- hollow interior, open top ----
inner = (cq.Workplane("XY").workplane(offset=base_t)
         .box(L - 2 * wall, W - 2 * wall, H - base_t + 2.0, centered=(True, True, False))
         .edges("|Z").fillet(r_in))
body = body.cut(inner)

# ---- centre rib across the width, raised 3 mm above the floor ----
rib = (cq.Workplane("XY").workplane(offset=base_t)
       .box(8.0, W - 2 * wall + 1.0, 3.0, centered=(True, True, False))
       .edges(">Z").fillet(1.0))
body = body.union(rib)

# ---- drainage slots flanking the rib (through the base) ----
cutters = []
for sx in (14.0, 28.0, 42.0):
    for sign in (1, -1):
        s = (cq.Workplane("XY").workplane(offset=-1.0)
             .box(7.0, 44.0, base_t + 2.0, centered=(True, True, False))
             .edges("|Z").fillet(3.0)
             .translate((sign * sx, 0.0, 0.0)))
        cutters.append(s)
slot_cut = cutters[0]
for s in cutters[1:]:
    slot_cut = slot_cut.union(s)
body = body.cut(slot_cut)

# ---- soften the rim ----
body = body.faces(">Z").edges().fillet(1.0)

result = body
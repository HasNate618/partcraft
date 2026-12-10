import cadquery as cq

# --- Parameters (mm) ---
outer_d   = 110.0          # outer diameter
height    = 150.0          # overall height
wall      = 3.0            # wall thickness
base_t    = 5.0            # base thickness
r_out     = outer_d / 2.0
r_in      = r_out - wall   # 52.0

slot_w    = 30.0           # spoon slot width
slot_h    = 60.0           # spoon slot height (from slot bottom to rim)
drain_d   = 12.0

# --- Body ---
result = cq.Workplane("XY").circle(r_out).extrude(height)

# --- Hollow out the inside (leaves the 5 mm base) ---
inner = (
    cq.Workplane("XY")
    .workplane(offset=base_t)
    .circle(r_in)
    .extrude(height)
)
result = result.cut(inner)

# --- Spoon slot: 30 wide x 60 tall, open at the rim, round bottom ---
# Plane at the front (-Y), local x = global X, local y = global Z, extrudes into the wall
slot_plane = cq.Plane(origin=(0, -45, 0), xDir=(1, 0, 0), normal=(0, -1, 0))
slot_z_bottom = height - slot_h          # 90.0
slot_r = slot_w / 2.0                    # 15.0 full-round bottom
slot = (
    cq.Workplane(slot_plane)
    .moveTo(-slot_r, height + 20.0)
    .lineTo(-slot_r, slot_z_bottom + slot_r)
    .threePointArc((0.0, slot_z_bottom), (slot_r, slot_z_bottom + slot_r))
    .lineTo(slot_r, height + 20.0)
    .close()
    .extrude(30.0)
)
result = result.cut(slot)

# --- 12 mm drain hole in the base ---
drain = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(drain_d / 2.0)
    .extrude(base_t + 2.0)
)
result = result.cut(drain)

# --- Soften the bottom outer edge for printing ---
result = result.faces("<Z").edges().fillet(1.5)

result = result.clean()
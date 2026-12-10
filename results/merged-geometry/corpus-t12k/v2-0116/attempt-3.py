import cadquery as cq

# ---------------- parameters ----------------
L, W, H = 170.0, 78.0, 74.0        # outer length (X), width (Y), height (Z)
wall, base = 3.0, 3.0              # wall / floor thickness
r_out, r_in = 8.0, 5.0             # vertical corner radii
floor_fillet = 2.0
front_drop = 16.0                  # how far the front wall dips down
scoop_half = 60.0                  # half-length of the scooped front
div_t, div_h = 3.0, 69.0           # divider thickness / height
bag_slot_y = 73.0                  # divider length (flush at front, 1 mm into rear wall)

# ---------------- outer shell ----------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(r_out)
)

# ---------------- scooped front rim (cut on the solid block first) ----------------
# circular arc passing through (0, H-front_drop) and (+-scoop_half, H)
Rs = (scoop_half ** 2 + front_drop ** 2) / (2.0 * front_drop)
cz = (H - front_drop) + Rs
scoop_box = (
    cq.Workplane("XY")
    .box(L + 4.0, 22.0, front_drop + 4.0, centered=(True, True, False))
    .translate((0.0, -30.0, H - front_drop))
)
scoop_cyl = cq.Workplane("XZ").circle(Rs).extrude(60.0).translate((0.0, 0.0, cz))
scoop_tool = scoop_box.intersect(scoop_cyl)
body = outer.cut(scoop_tool)

# ---------------- inner cavity (open top) ----------------
inner = (
    cq.Workplane("XY")
    .workplane(offset=base)
    .rect(L - 2.0 * wall, W - 2.0 * wall)
    .extrude(H)
    .edges("|Z")
    .fillet(r_in)
)
inner = inner.faces("<Z").edges().fillet(floor_fillet)
body = body.cut(inner)

# ---------------- centre divider ----------------
divider = (
    cq.Workplane("XY")
    .box(div_t, bag_slot_y, div_h - 2.0, centered=(True, True, False))
    .edges(">Z")
    .fillet(1.0)
    .translate((0.0, 0.5, 2.0))
)
result = body.union(divider)
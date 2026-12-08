import cadquery as cq

# Shallow entry-table tray for keys, coins and a dog tag
# Outer footprint 180 x 120 mm, wall height 22 mm, floor 3 mm, walls 3 mm,
# plus a 4 mm wide outward lip flange around the top edge.

W, D, H = 180.0, 120.0, 22.0   # outer width, depth, wall height
wall = 3.0                     # side wall thickness
floor = 3.0                    # floor thickness
lip_w = 4.0                    # outward lip flange width
lip_t = 3.0                    # lip flange thickness
r_out = 20.0                   # outer corner radius

# Main body with rounded corners
outer = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(r_out)
)

# Outward lip flange at the top rim
lip = (
    cq.Workplane("XY")
    .workplane(offset=H - lip_t)
    .box(W + 2 * lip_w, D + 2 * lip_w, lip_t, centered=(True, True, False))
    .edges("|Z")
    .fillet(r_out + lip_w)
)

body = outer.union(lip)

# Pocket cavity, with rounded inner corners and a rounded inner floor edge
pocket = (
    cq.Workplane("XY")
    .workplane(offset=floor)
    .box(W - 2 * wall, D - 2 * wall, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(r_out - wall)
    .edges("<Z")
    .fillet(2.0)
)

result = body.cut(pocket)

# Soften the top rim edges for comfort
result = result.edges(">Z").chamfer(0.8)
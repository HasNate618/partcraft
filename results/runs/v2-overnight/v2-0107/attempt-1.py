import cadquery as cq

# Printable shell for a typical wall-wart power brick (~50 x 50 x 30 mm).
# One-piece shell, open on the wall side (z = 0), printed open-face-down.
# All dimensions in millimetres.

inner = 52.0          # cavity width/depth, ~1 mm clearance around brick
wall = 2.0            # shell wall thickness
depth = 32.0          # cavity depth (brick ~30 mm + clearance)
outer_w = inner + 2 * wall   # 56 mm outer footprint
outer_h = depth + wall       # 34 mm overall height

# Outer body, open at the bottom (z = 0)
shell = (
    cq.Workplane("XY")
    .box(outer_w, outer_w, outer_h, centered=(True, True, False))
    .edges("|Z")
    .fillet(3.0)
)

# Hollow cavity, open toward the wall
cavity = (
    cq.Workplane("XY")
    .box(inner, inner, depth, centered=(True, True, False))
    .edges("|Z")
    .fillet(2.0)
)
shell = shell.cut(cavity)

# Prong slots through the front (top) wall for NEMA 1-15 blades:
# blades 6.35 mm wide x 1.5 mm thick, centres 12.7 mm apart.
slot_w, slot_t, spacing = 6.9, 2.2, 12.7
for x in (-spacing / 2.0, spacing / 2.0):
    slot = (
        cq.Workplane("XY", origin=(x, 0, depth - 1.0))
        .box(slot_w, slot_t, wall + 2.0, centered=(True, True, False))
    )
    shell = shell.cut(slot)

# Cable exit hole: 6 mm diameter through one side wall,
# centred 12 mm up from the open face.
cable = (
    cq.Workplane("YZ", origin=(outer_w / 2.0 - wall - 1.0, 0, 12.0))
    .circle(3.0)
    .extrude(wall + 2.0)
)
shell = shell.cut(cable)

result = shell
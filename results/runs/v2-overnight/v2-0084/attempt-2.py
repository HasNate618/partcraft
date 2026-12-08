import cadquery as cq

# Single-gang wall plate adapter for an 86 x 86 mm box
# Plate: 86 x 86 x 3 mm, front at z=3, back at z=0
# Central 40 mm barrel-jack opening, M3 clearance holes 60 mm apart
# Back lip: 2 mm deep square ring snapping behind the box flange

plate = cq.Workplane("XY").box(86, 86, 3, centered=(True, True, False))
plate = plate.edges("|Z").fillet(4)                 # rounded corners
plate = plate.faces(">Z").edges().chamfer(1)        # 1 mm chamfer on front edges

# Back lip: 2 mm tall ring, 50 mm outer / 46 mm inner, hangs below z=0
lip = cq.Workplane("XY").rect(50, 50).rect(46, 46).extrude(-2)

# Snap bead near the lip tip: 0.6 mm proud, ramped for insertion
bead = (cq.Workplane("XY", origin=(0, 0, -1.3))
        .rect(51.6, 51.6)
        .workplane(offset=-0.7)
        .rect(49.6, 49.6)
        .loft())

combined = plate.union(lip).union(bead)

# Clear the inner opening through lip and bead
combined = combined.cut(cq.Workplane("XY").rect(46, 46).extrude(-2))

# Central 40 mm barrel-jack opening through the plate
combined = combined.cut(cq.Workplane("XY", origin=(0, 0, -1)).circle(20).extrude(5))

# 1 mm chamfer on the front edge of the central opening
combined = combined.faces(">Z").edges("%CIRCLE").chamfer(1)

# Two M3 clearance holes (3.4 mm dia) 60 mm apart on the horizontal axis
for x in (30, -30):
    combined = combined.cut(
        cq.Workplane("XY", origin=(x, 0, -1)).circle(1.7).extrude(5))
    # small lead-in chamfer on each screw hole front edge
    combined = combined.cut(
        cq.Solid.makeCone(1.7, 2.1, 0.4, cq.Vector(x, 0, 2.6), cq.Vector(0, 0, 1)))

result = combined
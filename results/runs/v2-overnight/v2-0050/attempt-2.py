import cadquery as cq
import math

# --- Wall-mounted cable spool holder ---
# Back plate: 120 mm dia x 6 mm thick (wall face at z=0)
# Four 5 mm countersunk holes (90 deg csk, 10 mm csk dia). Note: a true 90 mm
# square pattern has a 127 mm diagonal, too large for a 120 mm plate, so the
# holes are placed on a 90 mm bolt circle at the 45 deg positions.
# Axle stub: 12 mm dia, projecting 70 mm from the plate front face.
# Removable end disc: 60 mm dia x 10 mm thick, 13 mm bore (slip fit on axle),
# with a 20 mm wide knurled grip tab for hand winding; a small cap on the axle
# tip retains it (fused here so the model is one solid).

plate_t = 6.0
plate_r = 60.0
axle_d = 12.0
axle_len = 70.0
disc_d = 60.0
disc_t = 10.0
bore_d = 13.0
tab_w = 20.0
tab_proj = 18.0  # radial projection of tab beyond disc rim

# Back plate with countersunk mounting holes
plate = cq.Workplane("XY").circle(plate_r).extrude(plate_t)
bc_r = 45.0  # 90 mm bolt circle
pts = [(bc_r * math.cos(math.radians(a)), bc_r * math.sin(math.radians(a)))
       for a in (45, 135, 225, 315)]
plate = plate.faces(">Z").workplane().pushPoints(pts).cskHole(5.0, 10.0, 90)

# Axle stub projecting 70 mm from the plate face
axle = (cq.Workplane("XY").workplane(offset=plate_t)
        .circle(axle_d / 2).extrude(axle_len))

# Retaining cap at axle tip (chamfered for easy hand removal)
cap = (cq.Workplane("XY").workplane(offset=plate_t + axle_len - 2)
       .circle(9.0).extrude(3.0))
cap = cap.edges(">Z").chamfer(0.8)

# End disc positioned near the axle tip
disc_z = plate_t + axle_len - disc_t - 2.0  # 64 mm
disc = (cq.Workplane("XY").workplane(offset=disc_z)
        .circle(disc_d / 2).extrude(disc_t))
disc = disc.faces(">Z").workplane().hole(bore_d)

# 20 mm wide knurled grip tab, radial, same thickness as disc
tab = (cq.Workplane("XY").workplane(offset=disc_z)
       .center(disc_d / 2 + tab_proj / 2 - 2.0, 0)
       .rect(tab_proj + 2.0, tab_w).extrude(disc_t))

# Fuse everything into one solid
result = plate.union(axle).union(cap).union(disc).union(tab).clean()

# Knurling: cut semicircular grooves into the tab's outer face and top face
# grooves on outer face (x = 48), running vertically
for y in (-8, -4, 0, 4, 8):
    cutter = cq.Workplane(obj=cq.Solid.makeCylinder(
        1.2, disc_t + 2, cq.Vector(disc_d / 2 + tab_proj, y, disc_z - 1),
        cq.Vector(0, 0, 1)))
    result = result.cut(cutter)
# grooves on top face (z = disc_z + disc_t), running across the tab width
for x in (32, 35.5, 39, 42.5, 46):
    cutter = cq.Workplane(obj=cq.Solid.makeCylinder(
        1.2, tab_w + 4, cq.Vector(x, -(tab_w / 2 + 2), disc_z + disc_t),
        cq.Vector(0, 1, 0)))
    result = result.cut(cutter)
result = result.clean()
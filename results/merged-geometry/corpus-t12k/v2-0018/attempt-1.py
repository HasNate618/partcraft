import cadquery as cq

# Model axes (this is the PRINT orientation):
#   X = out from the wall   (horizontal)
#   Y = "up" when the hook is on the wall (horizontal on the bed)
#   Z = across the wall  -> printed vertically, so every wall is vertical
#       (the hook profile lies flat on the bed, no supports needed)

# ---------------- wall plate: 6 thick, 60 tall, 45 wide ----------------
plate = cq.Workplane("XY").box(6, 60, 45).translate((3, 0, 0))
plate = plate.edges("|X").fillet(3)          # rounded plate outline

# ---------------- hook arm: 16 mm rod swept out and up ----------------
# path starts inside the plate, runs out horizontally, bends up 90 deg
path = (
    cq.Workplane("XY")
    .moveTo(2, -20)
    .lineTo(36, -20)
    .threePointArc((44.485, -16.485), (48, -8))   # R12 bend, tangent both ends
    .lineTo(48, 6)
)
profile = cq.Workplane("YZ", origin=(2, 0, 0)).center(-20, 0).circle(8)
arm = profile.sweep(path, isFrenet=True)

# round off the tip of the upturned end
arm = arm.union(cq.Workplane("XY", origin=(48, 6, 0)).sphere(8))

part = plate.union(arm)

# ---------------- two countersunk screw holes (5 mm, 90 deg csk) -------
for y in (-2.0, 22.0):
    drill = cq.Workplane("YZ").center(y, 0).circle(2.5).extrude(20)
    csk = (
        cq.Solid.makeCone(2.5, 5.0, 2.5)
        .rotate((0, 0, 0), (0, 1, 0), 90)
        .translate(cq.Vector(3.5, y, 0))
    )
    part = part.cut(drill).cut(csk)

# drop onto the bed
result = part.translate((0, 0, 22.5))
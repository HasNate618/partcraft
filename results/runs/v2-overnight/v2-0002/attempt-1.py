import cadquery as cq

# Chunky wall hook for a heavy winter coat.
# Print orientation: flat back (z=0) on the bed, arm pointing straight up.
# All dimensions in mm.

# --- Back plate: 44 wide x 90 tall x 8 thick, rounded corners ---
plate = cq.Workplane("XY").box(44, 90, 8, centered=(True, True, False))
plate = plate.edges("|Z").fillet(8)

# --- Flared root cone where the arm meets the plate (strength) ---
root = (
    cq.Workplane("XY", origin=(0, 0, 8))
    .circle(16)
    .workplane(offset=12)
    .circle(11)
    .loft()
)

# --- Hook arm: 22 mm diameter, swept along a path in the YZ plane ---
# straight out 37 mm, quarter bend radius 18, then 5 mm of straight tip
path = (
    cq.Workplane("YZ")
    .moveTo(0, 8)
    .lineTo(0, 45)
    .threePointArc((5.272, 57.728), (18, 63))
    .lineTo(18, 68)
)
arm = cq.Workplane("XY", origin=(0, 0, 8)).circle(11).sweep(path)

# --- Ball tip so coats don't catch or slide off ---
tip = cq.Workplane("XY").sphere(11).translate((0, 18, 68))

# --- Central gusset rib under the arm (triangle, 8 mm thick) ---
gusset = (
    cq.Workplane("YZ")
    .workplane(offset=-4)
    .polyline([(-8, 8), (-28, 8), (-8, 38)])
    .close()
    .extrude(8)
)

hook = plate.union(root).union(arm).union(tip).union(gusset)

# --- Two countersunk screw holes, 5.5 through / 11 csk, 70 mm apart ---
for y in (35, -35):
    hole = cq.Solid.makeCylinder(2.75, 12, cq.Vector(0, y, -1), cq.Vector(0, 0, 1))
    csk = cq.Solid.makeCone(2.75, 5.5, 2.75, cq.Vector(0, y, 5.25), cq.Vector(0, 0, 1))
    csk_top = cq.Solid.makeCylinder(5.5, 2, cq.Vector(0, y, 8), cq.Vector(0, 0, 1))
    hook = hook.cut(hole).cut(csk).cut(csk_top)

result = hook
import cadquery as cq

# Hinged microSD door for a handheld console shell
# Panel: 18 x 14 x 1.5 mm, outer face at z=0, inner face at z=1.5
# Hinge edge at x = -9; latch edge at x = +9

panel = cq.Workplane("XY").box(18, 14, 1.5, centered=(True, True, False))  # z 0..1.5

# Lip on inner face: 1.2 mm tall rim, overlaps a 14 x 10 mm card-slot opening
# by 0.8 mm all round -> lip outer 15.6 x 11.6, lip inner 14 x 10 (0.8 mm wall)
lip = (
    cq.Workplane("XY", origin=(0, 0, 1.5))
    .rect(15.6, 11.6)
    .rect(14.0, 10.0)
    .extrude(1.2)
)

# Integral hinge pin: 2 mm dia, 12 mm long, axis along Y at the hinge edge,
# mid-thickness so it runs in the body's 2.2 mm knuckles
pin = cq.Workplane("XY").add(
    cq.Solid.makeCylinder(1.0, 12.0, cq.Vector(-9, -6, 0.75), cq.Vector(0, 1, 0))
)

# Detent bump: 0.6 mm rounded bump on the latch edge face (x = 9), snaps closed
bump = cq.Workplane("XY").sphere(0.75).translate((8.85, 0, 0.75))

# Finger scoop: 12 x 5 mm elliptical pocket, 0.6 mm deep, on the outer face
scoop = (
    cq.Workplane("XY", origin=(2, 0, -0.05))
    .ellipse(6.0, 2.5)
    .extrude(0.65)
)

result = panel.union(lip).union(pin).union(bump).cut(scoop)
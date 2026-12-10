import cadquery as cq

minor_r     = 3.25
head_r      = 12.00
head_h      = 12.00
shoulder_z  = 15.00
tip_z       = 34.00

body = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(head_r, 0)
    .lineTo(head_r, head_h - 1.0)
    .lineTo(head_r - 1.0, head_h)
    .lineTo(6.0, head_h)
    .lineTo(minor_r, shoulder_z)
    .lineTo(minor_r, tip_z - 0.6)
    .lineTo(minor_r - 0.85, tip_z)
    .lineTo(0, tip_z)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

result = body
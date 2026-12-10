import cadquery as cq

# Test A: simple profile in XZ revolved about global Z
result = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(9.0, 0)
    .lineTo(9.0, 10.0)
    .lineTo(0, 10.0)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)
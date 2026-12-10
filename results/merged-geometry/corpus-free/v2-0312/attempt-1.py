import cadquery as cq

# Closed profile in the XZ plane: (radius, height) pairs, revolved about the Z axis.
# Wall ~2.5 mm, tapered body, flat rim, recessed foot ring so it sits flat.
profile = [
    (0.00, 3.00),    # centre of the inner floor
    (20.40, 3.00),   # inner floor edge
    (22.10, 4.90),   # chamfered inner bottom corner (easy to wipe out)
    (27.50, 48.00),  # inner wall top  -> inner depth 45 mm
    (29.60, 48.00),  # flat rim (2.5 mm wide)
    (29.93, 47.40),  # small rim bevel
    (24.10, 0.80),   # tapered outer wall (0.125 mm/mm draft)
    (23.30, 0.00),   # bottom outer chamfer
    (20.60, 0.00),   # foot ring inner edge (2.7 mm wide ring)
    (20.60, 1.20),   # recess wall
    (0.00, 1.20),    # recess ceiling centre (floor 1.8 mm thick)
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0), (0, 1))
)

result = body

assert result.solids().size() == 1, result.solids().size()
assert result.val().isValid()
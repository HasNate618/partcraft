import cadquery as cq

# ---------------------------------------------------------------
# Over-the-door coat hook
# Built in PRINT orientation: the whole part is a single prism
# (profile extruded 44 mm along Z) so every layer is identical
# and there are no overhangs at all.
# ---------------------------------------------------------------

prof = (
    cq.Workplane("XY")
    # back (room-side-away) arm, outer face
    .moveTo(-5, -90)
    .lineTo(-5, 3)
    .threePointArc((-4.12, 5.12), (-2, 6))      # rounded top-left corner
    .lineTo(46, 6)
    .threePointArc((48.12, 5.12), (49, 3))      # rounded top-right corner
    # front strap, outer face, down to the start of the hook bend
    .lineTo(49, -55)
    # inner surface of the J-bend (R 18.5 about (67.5,-55))
    .threePointArc((67.5, -73.5), (86, -55))
    # up-tip inner face
    .lineTo(86, -35)
    # rounded tip
    .threePointArc((89.5, -31.5), (93, -35))
    # up-tip outer face
    .lineTo(93, -55)
    # outer surface of the J-bend (R 25.5 about (67.5,-55))
    .threePointArc((67.5, -80.5), (42, -55))
    # front strap inner face, up to the fillet under the cap
    .lineTo(42, -5)
    .threePointArc((40.536, -1.464), (37, 0))   # fillet, R5
    # underside of the door cap
    .lineTo(5, 0)
    .threePointArc((1.464, -1.464), (0, -5))    # fillet, R5
    # back arm inner face
    .lineTo(0, -90)
    .close()
    .extrude(44)
)

# split the hook into three prongs (slots run through the whole hook,
# including the up-tip, but leave the strap solid)
for z0, z1 in ((10, 17), (27, 34)):
    prof = prof.cut(
        cq.Workplane("XY")
        .box(80, 120, z1 - z0)
        .translate((89, -50, (z0 + z1) / 2.0))
    )

result = prof

print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen,
      "solids:", len(result.solids().vals()))
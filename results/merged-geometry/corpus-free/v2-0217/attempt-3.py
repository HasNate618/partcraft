import cadquery as cq

# Single revolved cross-section: base with grip grooves, flared skirt,
# rounded rim, shallow dished interior. No booleans -> watertight.

prof = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    # base underside: two 6 mm wide x 3 mm deep grooves for silicone cord
    .lineTo(18.0, 0.0)
    .lineTo(18.0, 3.0)
    .lineTo(24.0, 3.0)
    .lineTo(24.0, 0.0)
    .lineTo(30.0, 0.0)
    .lineTo(30.0, 3.0)
    .lineTo(36.0, 3.0)
    .lineTo(36.0, 0.0)
    .lineTo(44.6, 0.0)
    # bed-contact chamfer
    .lineTo(46.6, 1.78)
    # flared outer skirt
    .lineTo(80.0, 39.0)
    # rounded outer rim r3
    .threePointArc((79.12, 41.12), (77.0, 42.0))
    # rim top, then 1 mm wash-out chamfer on the inner lip
    .lineTo(74.0, 42.0)
    .lineTo(73.0, 41.0)
    # shallow dished interior
    .threePointArc((32.0, 13.0), (0.0, 10.0))
    .close()
)

result = prof.revolve(360, (0, 0, 0), (0, 1, 0))
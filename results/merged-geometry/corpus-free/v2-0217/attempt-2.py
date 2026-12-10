import cadquery as cq

# All features are built into a single revolved cross-section: no booleans,
# no fillet operations -> guaranteed watertight.

prof = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    # --- base underside with two grip grooves for silicone cord ---
    .lineTo(18.0, 0.0)
    .lineTo(18.0, 3.0)
    .lineTo(24.0, 3.0)
    .lineTo(24.0, 0.0)
    .lineTo(30.0, 0.0)
    .lineTo(30.0, 3.0)
    .lineTo(36.0, 3.0)
    .lineTo(36.0, 0.0)
    .lineTo(44.6, 0.0)
    # --- small bed-contact chamfer ---
    .lineTo(46.6, 1.78)
    # --- flared outer skirt up to the rim ---
    .lineTo(80.0, 39.0)
    # --- rounded outer rim (r3) ---
    .threePointArc((79.12, 41.12), (77.0, 42.0))
    # --- flat rim top ---
    .lineTo(73.0, 42.0)
    # --- shallow dished inner surface down to the floor ---
    .threePointArc((32.0, 13.0), (0.0, 10.0))
    .close()
)

result = prof.revolve(360, (0, 0, 0), (0, 1, 0))
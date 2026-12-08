import cadquery as cq

# Nozzle shroud for a heat gun - all dimensions in mm.
# Assumed heat-gun outlet barrel: ~40 mm diameter, so the base sleeve
# slides over it with a 40 mm bore and 46 mm outside diameter.
#
# Layout (axis = Z, base at Z=0, tip at Z=60):
#   Z 0..20   : cylindrical sleeve, ID 40 / OD 46 (slips over the gun barrel)
#   Z 20..57.5: outer taper from OD 46 down to OD 22 (concentrates the stream)
#   Z 57.5..60: small aiming lip - a 4 mm wide, 2.5 mm thick flange ring at the tip
#   Inner bore: 40 mm sleeve bore tapering to a 15 mm outlet at the tip
#
# Built as a single revolved profile so the solid is watertight and connected.

pts = [
    (20.0, 0.0),    # inner bore at base (ID 40)
    (23.0, 0.0),    # outer radius at base (OD 46)
    (23.0, 20.0),   # sleeve outside, top of slip-on section
    (11.0, 57.5),   # taper down to OD 22 just below the lip
    (15.0, 57.5),   # lip flange outer edge (OD 30)
    (15.0, 60.0),   # lip flange front face
    (8.5, 60.0),    # tip face, small chamfer start at bore entry
    (7.5, 59.0),    # 1 mm lead-in chamfer into the 15 mm outlet bore
    (20.0, 20.0),   # inner taper back up to the 40 mm sleeve bore
]

# Profile drawn on XY with x = radius, y = axial position; revolve about Y.
result = (
    cq.Workplane("XY")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)
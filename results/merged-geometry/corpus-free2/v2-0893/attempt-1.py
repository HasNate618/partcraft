import cadquery as cq

# Grooved wire-guide roller
# Axis along Z, roller centered on origin.
# OD 20 mm, width 12 mm, bore 5 mm.
# Symmetric V-groove with 45-degree flanks, 2.5 mm deep,
# rounded root radius 0.8 mm -> root diameter 15 mm.

r_outer = 10.0
r_bore = 2.5
z_half = 6.0

# Groove geometry in (radius, z) profile coordinates
r_root = 7.5
root_fillet = 0.8
arc_center_r = r_root + root_fillet          # 8.3
tangent_r = arc_center_r - root_fillet * 0.70710678  # arc tangent point for 45 deg flank
tangent_z = root_fillet * 0.70710678
# Extend 45-degree flank to the outer radius
groove_edge_z = tangent_z + (r_outer - tangent_r)

profile = (
    cq.Workplane("XZ")
    .moveTo(3.0, -z_half)          # bottom bore chamfer start
    .lineTo(9.5, -z_half)          # bottom face
    .lineTo(r_outer, -z_half + 0.5)  # outer bottom chamfer
    .lineTo(r_outer, -groove_edge_z) # lower outer band
    .lineTo(tangent_r, -tangent_z)   # lower 45-degree flank
    .threePointArc((r_root, 0.0), (tangent_r, tangent_z))  # rounded groove root
    .lineTo(r_outer, groove_edge_z)  # upper 45-degree flank
    .lineTo(r_outer, z_half - 0.5)   # upper outer band
    .lineTo(9.5, z_half)            # outer top chamfer
    .lineTo(3.0, z_half)            # top face
    .lineTo(r_bore, z_half - 0.5)   # top bore chamfer
    .lineTo(r_bore, -z_half + 0.5)  # bore
    .close()
)

result = profile.revolve(360, (0, 0), (0, 1))
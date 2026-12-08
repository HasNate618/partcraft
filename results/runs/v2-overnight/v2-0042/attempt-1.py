import cadquery as cq

# Wall-mounted ethernet coil holder
# - Backplate 60 x 100 x 5 mm, rounded corners, two countersunk screw holes (M4)
# - Large hook for the main coil (~50 mm protrusion, 18 mm retaining lip)
# - Small hook below for a patch cable or velcro strap
# Print orientation: back face on the bed, hooks pointing up.

plate_w, plate_h, plate_t = 60.0, 100.0, 5.0

# --- backplate ---
plate = cq.Workplane("XY").box(plate_w, plate_h, plate_t, centered=(True, True, False))
plate = plate.edges("|Z").fillet(8.0)

# --- hook profile helper (side profile in YZ plane, extruded along X) ---
# profile points given as (y, z) with wall face at z = plate_t
def hook(y0, y1, z_root, z_tip, z_lip_in, y_lip_top):
    # L-shaped hook: arm y0..y1 from z_root to z_tip, lip at far end rising to y_lip_top
    return [(y0, z_root), (y1, z_root), (y1, z_lip_in),
            (y_lip_top, z_lip_in), (y_lip_top, z_tip), (y0, z_tip)]

# main hook: 14 mm wide, arm 10 mm thick, 50 mm reach, 18 mm lip
main_pts = hook(-7.0, 3.0, plate_t, 55.0, 45.0, 21.0)
main_hook = (cq.Workplane("YZ")
             .polyline(main_pts).close()
             .extrude(7.0, both=True))

# small hook: 12 mm wide, centered 28 mm below main hook
dy = -28.0
small_pts = [(y + dy, z) for (y, z) in hook(-5.0, 2.0, plate_t, 32.0, 24.0, 12.0)]
small_hook = (cq.Workplane("YZ")
              .polyline(small_pts).close()
              .extrude(6.0, both=True))

result = plate.union(main_hook).union(small_hook)

# --- fillets: inner cradle corners, rounded tips, reinforced roots ---
result = result.edges(cq.NearestToPointSelector((0, 3, 45))).fillet(6.0)    # main inner corner
result = result.edges(cq.NearestToPointSelector((0, -26, 24))).fillet(4.0)  # small inner corner
result = result.edges(cq.NearestToPointSelector((0, 21, 55))).fillet(3.0)   # main lip top outer
result = result.edges(cq.NearestToPointSelector((0, -7, 55))).fillet(3.0)   # main tip corner
result = result.edges(cq.NearestToPointSelector((0, -16, 32))).fillet(2.0)  # small lip top outer
result = result.edges(cq.NearestToPointSelector((0, -33, 32))).fillet(2.0)  # small tip corner
result = result.edges(cq.NearestToPointSelector((0, -7, 5))).fillet(3.0)    # main root
result = result.edges(cq.NearestToPointSelector((0, -33, 5))).fillet(2.5)   # small root

# --- countersunk screw holes (M4 clearance, 90 deg csk) ---
for y in (44.0, -44.0):
    hole = cq.Solid.makeCylinder(2.25, plate_t + 2, cq.Vector(0, y, -1), cq.Vector(0, 0, 1))
    csk = cq.Solid.makeCone(2.25, 4.5, 2.25, cq.Vector(0, y, plate_t - 2.25), cq.Vector(0, 0, 1))
    result = result.cut(cq.Workplane(obj=hole)).cut(cq.Workplane(obj=csk))

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)
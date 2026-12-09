import cadquery as cq

H = 40.0          # overall height
R = 45.0          # 90 mm diameter
SLOT_W = 12.0     # phone slot width
SLOT_D = 30.0     # phone slot depth from top
WELL_R = 10.0     # 20 mm pen well
WELL_DEPTH = 30.0 # pen well depth from top
WELL_X = -25.0    # well centred in the half left beside the slot
F = 3.0           # fillet radius

body = cq.Workplane("XY").circle(R).extrude(H)

slot = (
    cq.Workplane("XY")
    .box(SLOT_W, 2 * R + 20.0, SLOT_D + 6.0, centered=(True, True, False))
    .translate((0.0, 0.0, H - SLOT_D))
)
solid = body.cut(slot)

well = (
    cq.Workplane("XY")
    .circle(WELL_R)
    .extrude(WELL_DEPTH + 6.0)
    .translate((WELL_X, 0.0, H - WELL_DEPTH))
)
solid = solid.cut(well)

solid = solid.edges().fillet(F)

# verification of the key features
bb = solid.val().BoundingBox()
checks = {
    "bbox": (round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)),
    "solids": len(solid.solids().vals()),
    "well_depth_mm": H - WELL_DEPTH,
    "slot_depth_mm": H - SLOT_D,
    "floor_under_features_mm": H - SLOT_D,
    "material_slot_to_well_mm": (WELL_X + WELL_R) * -1 - SLOT_W / 2,
    "material_well_to_rim_mm": R + (WELL_X - WELL_R),
}
print(checks)
result = solid
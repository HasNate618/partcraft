import cadquery as cq

plate_len, plate_w, t, leg_h = 80.0, 40.0, 8.0, 60.0

profile = (
    cq.Workplane("XY")
    .moveTo(0.0, 0.0)
    .lineTo(plate_len, 0.0)
    .lineTo(plate_len, t)
    .lineTo(t, t)
    .lineTo(t, leg_h)
    .lineTo(0.0, leg_h)
    .close()
)
bracket = profile.extrude(plate_w / 2.0, both=True).rotate((0, 0, 0), (1, 0, 0), 90)

sel = cq.selectors.NearestToPointSelector
bracket = bracket.edges(sel((t, 0.0, t))).fillet(10.0)
bracket = bracket.edges(sel((t, 0.0, leg_h))).fillet(3.5)
bracket = bracket.edges(sel((0.0, 0.0, leg_h))).fillet(3.5)
bracket = bracket.edges(sel((plate_len, 0.0, 0.0))).fillet(3.5)
bracket = bracket.edges(sel((plate_len, 0.0, t))).fillet(3.5)

# DIAGNOSTIC: report the cutter alone first (its own bbox shows where it sits)
base_slot = (
    cq.Workplane("XY", origin=(46.0, 0.0, 4.0))
    .slot2D(48.0, 10.0)
    .extrude(16.0, both=True)
)
print("cutter bbox:", base_slot.val().BoundingBox())
result = bracket.cut(base_slot)
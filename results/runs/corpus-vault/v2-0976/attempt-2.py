import cadquery as cq

# ---------------- parameters (mm) ----------------
plate_len = 80.0        # base plate length (X)
plate_w   = 40.0        # base plate width  (Y)
t         = 8.0         # plate / leg thickness
leg_h     = 60.0        # overall height of the vertical leg

slot_w        = 10.0    # slot width, both slots (M10 bolt clearance)
base_slot_len = 48.0    # overall length of the base slot
base_slot_cx  = 46.0    # base slot centre along X
leg_slot_len  = 30.0    # overall length of the upright slot
leg_slot_cz   = 36.0    # upright slot centre height

r_inner  = 10.0         # concave inside-corner fillet (stress relief)
r_corner = 3.5          # leg top / base far-end corner fillets

# ---------------- L-shaped blank ----------------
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
# extrude the profile across the width, then stand it up so Z is up
bracket = profile.extrude(plate_w / 2.0, both=True).rotate((0, 0, 0), (1, 0, 0), 90)

# ---------------- soften the corners (3D edge fillets) ----------------
sel = cq.selectors.NearestToPointSelector
bracket = bracket.edges(sel((t, 0.0, t))).fillet(r_inner)            # inside corner
bracket = bracket.edges(sel((t, 0.0, leg_h))).fillet(r_corner)       # leg top, inner
bracket = bracket.edges(sel((0.0, 0.0, leg_h))).fillet(r_corner)     # leg top, outer
bracket = bracket.edges(sel((plate_len, 0.0, 0.0))).fillet(r_corner) # base far end, low
bracket = bracket.edges(sel((plate_len, 0.0, t))).fillet(r_corner)   # base far end, up

# ---------------- adjustment slots ----------------
# slot through the base plate, elongated along X
base_slot = (
    cq.Workplane("XY", origin=(base_slot_cx, 0.0, t / 2.0))
    .slot2D(base_slot_len, slot_w)
    .extrude(2.0 * t, both=True)
)
# slot through the upright, elongated along Z
leg_slot = (
    cq.Workplane("XZ", origin=(t / 2.0, 0.0, leg_slot_cz))
    .slot2D(leg_slot_len, slot_w, angle=90)
    .extrude(2.0 * t, both=True)
)

result = bracket.cut(base_slot).cut(leg_slot)
import cadquery as cq

# ---------------- parameters (mm)
H          = 14.0      # clamp depth along the tube axis (= print height, lies flat on bed)
TUBE_D     = 22.0      # stand tube diameter it snaps onto
TUBE_BORE_R= TUBE_D/2 + 0.25
STAND_OR   = 16.0      # outer radius of stand jaw  -> wall ~4.55
STAND_LIP  = 20.5      # gap between snap lips (tube must squeeze past -> retention)
STAND_MOUTH= 26.0      # gap at the outer mouth (lead-in flare)

CABLE_D    = 6.5       # guitar jack cable diameter
CABLE_BORE_R = CABLE_D/2 + 0.2
CABLE_OR   = 7.6
CABLE_LIP  = 5.6       # lip gap for the cable
CABLE_MOUTH= 8.4
CY         = 21.0      # centre of cable jaw, gives ~6.3 mm of material between the two bores

# ---------------- body: two rings merged
stand_ring = cq.Workplane("XY").circle(STAND_OR).extrude(H)
cable_ring = cq.Workplane("XY").center(0, CY).circle(CABLE_OR).extrude(H)
body = stand_ring.union(cable_ring)

# ---------------- bores
stand_bore = cq.Workplane("XY").circle(TUBE_BORE_R).extrude(H)
cable_bore = cq.Workplane("XY").center(0, CY).circle(CABLE_BORE_R).extrude(H)

# ---------------- tapered snap slots (wide at the mouth, narrow at the lip)
stand_slot = (
    cq.Workplane("XY")
      .polyline([(-STAND_MOUTH/2, -STAND_OR-5),
                 ( STAND_MOUTH/2, -STAND_OR-5),
                 ( STAND_LIP/2,   0),
                 (-STAND_LIP/2,   0)])
      .close()
      .extrude(H)
)
cable_slot = (
    cq.Workplane("XY")
      .polyline([(-CABLE_MOUTH/2, CY+CABLE_OR+5),
                 ( CABLE_MOUTH/2, CY+CABLE_OR+5),
                 ( CABLE_LIP/2,   CY),
                 (-CABLE_LIP/2,   CY)])
      .close()
      .extrude(H)
)

body = body.cut(stand_bore).cut(cable_bore).cut(stand_slot).cut(cable_slot)

# ---------------- soft chamfers on the top face of the outer edges
body = body.edges(
    cq.selectors.NearestToPointSelector((0, -STAND_OR, H))
).chamfer(1.2)

body = body.edges(
    cq.selectors.NearestToPointSelector((0, CY + CABLE_OR, H))
).chamfer(0.8)

result = body
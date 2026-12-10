import cadquery as cq

# ---------------- parameters (mm) ----------------
OD          = 90.0     # outer diameter
H           = 40.0     # overall height
SLOT_W      = 12.0     # phone slot width (fits a phone thickness)
SLOT_DEPTH  = 30.0     # phone slot depth from the top face
WELL_D      = 20.0     # pen well diameter
WELL_DEPTH  = 30.0     # pen well depth from the top face
WELL_Y      = -26.0    # pen well centre offset (front half, clear of the slot)
F           = 3.0      # fillet radius

R      = OD / 2.0
Z_SLOT = H - SLOT_DEPTH   # slot / well floor height
ZW     = SLOT_W / 2.0
RW     = WELL_D / 2.0

# ---------------- body: solid cylinder, rims rounded ----------------
body = cq.Workplane("XY").circle(R).extrude(H)
body = body.edges("<Z").fillet(F)   # bottom rim
body = body.edges(">Z").fillet(F)   # top rim (clean circle before cutting)

# ---------------- phone slot tool ----------------
# profile drawn on the YZ plane (u = Y, v = Z), extruded across X.
# 12 mm wide, floor 30 mm below the top, 3 mm round at the floor,
# 3 mm flare at the top opening so the phone lead-in edge is rounded.
k = F * 0.7071  # 45 deg chord helper
slot = (
    cq.Workplane("YZ")
    .moveTo(-(ZW - F), Z_SLOT)
    .lineTo(ZW - F, Z_SLOT)
    .threePointArc((ZW - F + k, Z_SLOT + F - k), (ZW, Z_SLOT + F))
    .lineTo(ZW, H - F)
    .threePointArc((ZW + F - k, H - F + k), (ZW + F, H))
    .lineTo(ZW + F, H + 20)
    .lineTo(-(ZW + F), H + 20)
    .lineTo(-(ZW + F), H)
    .threePointArc((-(ZW + F - k), H - F + k), (-ZW, H - F))
    .lineTo(-ZW, Z_SLOT + F)
    .threePointArc((-(ZW - F + k), Z_SLOT + F - k), (-(ZW - F), Z_SLOT))
    .close()
    .extrude(60, both=True)
)
body = body.cut(slot)

# ---------------- pen well tool ----------------
# revolved profile (r, z): 20 mm bore, floor 30 mm below the top,
# 3 mm round at the bottom, 3 mm flare at the rim.
well = (
    cq.Workplane("XZ")
    .moveTo(0, Z_SLOT)
    .lineTo(RW - F, Z_SLOT)
    .threePointArc((RW - F + k, Z_SLOT + F - k), (RW, Z_SLOT + F))
    .lineTo(RW, H - F)
    .threePointArc((RW + F - k, H - F + k), (RW + F, H))
    .lineTo(RW + F, H + 20)
    .lineTo(0, H + 20)
    .close()
    .revolve(360, (0, 0), (0, 1))
    .translate((0, WELL_Y, 0))
)
body = body.cut(well)

result = body
import cadquery as cq

# ---- Dimensions (mm) -------------------------------------------------
BOLT_DIA  = 8.0      # nominal bolt size (M8)
CLEARANCE = 0.8      # diametral slip clearance, FDM-friendly
BORE_DIA  = BOLT_DIA + CLEARANCE          # 8.8 mm through bore
WALL      = 2.6                           # wall thickness
OD_DIA    = BORE_DIA + 2 * WALL           # 14.0 mm outside diameter
LENGTH    = 30.0                          # spacer length
CHAM      = 0.8                           # 45 deg lead-in on all rims

# ---- Solid -----------------------------------------------------------
# Annular profile (OD circle minus bore circle) extruded to length,
# so the tube is born hollow and watertight in one step.
result = (
    cq.Workplane("XY")
    .circle(OD_DIA / 2)
    .circle(BORE_DIA / 2)
    .extrude(LENGTH)
)

# Break the four sharp rims (outer + bore, both ends)
result = result.edges("%CIRCLE").chamfer(CHAM)

result = result.clean()
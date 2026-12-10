import cadquery as cq

# ---- hook: flat bar bent into a hose hook (path in the YZ plane, 22 mm wide in X) ----
profile = (
    cq.Workplane("YZ")
    .moveTo(8, 31)
    .lineTo(88, 31)                       # lower arm, underside
    .threePointArc((131, 74), (88, 117))  # outer side of the 180 deg bend
    .lineTo(22, 117)                      # upper arm, top side
    .lineTo(22, 107)                      # tip
    .lineTo(88, 107)                      # upper arm, underside
    .threePointArc((121, 74), (88, 41))   # inner side of the bend
    .lineTo(8, 41)                        # lower arm, top side
    .close()
)
strip = profile.extrude(22).translate((-11, 0, 0))

# rounded tip so the hose is not chafed
tip = cq.Workplane("YZ").moveTo(22, 112).circle(5).extrude(22).translate((-11, 0, 0))

# ---- wall plate ----
plate = cq.Workplane("XY").box(80, 8, 130).translate((0, 4, 65))

result = strip.union(tip).union(plate)

# ---- 4x screw holes (M5 clearance) ----
holes = (
    cq.Workplane("XZ")
    .pushPoints([(-26, 20), (26, 20), (-26, 110), (26, 110)])
    .circle(2.75)
    .extrude(-20, both=True)
)
result = result.cut(holes)
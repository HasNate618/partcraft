import cadquery as cq

# Profile drawn in the XZ plane: local x = radius, local y = height (mm)
# Closed loop -> revolved 360 deg about the global Z axis.
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(44, 0)                              # flat bottom, R44
    .threePointArc((46.828, 1.172), (48, 4))    # R4 floor-to-wall fillet
    .lineTo(48, 20)                             # outer wall (vertical)
    .threePointArc((46.5, 21.5), (45, 20))      # rounded rim, R1.5
    .lineTo(45, 6)                              # inner wall of outer bowl
    .threePointArc((44.121, 3.879), (42, 3))    # R3 floor fillet
    .lineTo(18, 3)                              # annular coin channel floor
    .threePointArc((19.414, 3.586), (20, 5))    # R2 fillet at ring outer face
    .lineTo(20, 17)                             # ring divider, outer face
    .threePointArc((18.5, 18.5), (17, 17))      # ring divider round-over, R1.5
    .lineTo(17, 5)                              # ring divider, inner face
    .threePointArc((16.414, 3.586), (15, 3))    # R2 fillet into centre well
    .lineTo(0, 3)                               # centre well floor
    .close()
)

result = profile.revolve(360, (0, 0, 0), (0, 0, 1))
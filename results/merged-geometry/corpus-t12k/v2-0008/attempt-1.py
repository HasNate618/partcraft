import cadquery as cq

# ---------------- base plate ----------------
# 120 wide (X), 5 thick (Y, back face on Y=0), 60 tall (Z)
plate = cq.Workplane("XY").box(120, 5, 60, centered=(True, False, True))


def make_hook(xpos):
    """One 30 mm wide forward-facing J hook, profile in the YZ plane."""
    prof = (
        cq.Workplane("YZ")            # local u -> global Y, local v -> global Z
        .moveTo(4, -16)               # buried 1 mm into the plate
        .lineTo(19, -16)              # underside of the arm
        .threePointArc((23.243, -14.243), (25, -10))   # rounded front (R6)
        .lineTo(25, 3)                # front face of the lip
        .threePointArc((24.121, 5.121), (22, 6))       # top front round (R3)
        .lineTo(20, 6)                # lip top
        .threePointArc((17.879, 5.121), (17, 3))       # top rear round (R3)
        .lineTo(17, -5)               # lip back face
        .threePointArc((17.879, -7.121), (20, -8))     # inside fillet (R3)
        .lineTo(4, -8)                # top of the arm, back to the plate
        .close()
        .extrude(15, both=True)       # 30 mm wide, centred on x = xpos
    )
    return prof.translate((xpos, 0, 0))


# ---------------- three hooks, 35 mm apart ----------------
result = plate
for x in (-35, 0, 35):
    result = result.union(make_hook(x))

# ---------------- two 4 mm mounting holes in the top corners ----------------
holes = (
    cq.Workplane("XZ")                # normal = -Y, local u -> X, local v -> Z
    .pushPoints([(-50, 20), (50, 20)])
    .circle(2.0)
    .extrude(10, both=True)
)
result = result.cut(holes)
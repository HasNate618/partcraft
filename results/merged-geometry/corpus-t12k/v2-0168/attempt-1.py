import cadquery as cq

# Parameters
OD = 65.0            # outer diameter
R_OD = OD / 2.0      # outer radius 32.5
THK = 12.0           # thickness (spool is a disc, axis = Z)
GROOVE_W = 5.0       # groove width, measured along Z? -> actually around rim: radial depth
GROOVE_DEPTH = 4.0   # 4 mm deep cut into the rim (radial)
HOLE_D = 6.0         # centre hole diameter
SLOT_W = 3.0         # slot width from rim to centre hole
EAR_TALL = 8.0       # 8 mm tall retaining ears
EAR_IN = 10.0        # project 10 mm inward

# Base disc
result = cq.Workplane("XY").cylinder(THK, R_OD)

# Cable groove around the rim: 5 mm wide (along Z), 4 mm deep (radial)
# cut an annular groove on the outer surface
groove = (
    cq.Workplane("XY")
    .workplane(offset=THK / 2.0)
    .circle(R_OD + 1.0)
    .circle(R_OD - GROOVE_DEPTH)
    .extrude(GROOVE_W / 2.0, both=True)
)
result = result.cut(groove)

# Centre hole
result = result.cut(cq.Workplane("XY").circle(HOLE_D / 2.0).extrude(THK * 2, both=True))

# Slot from rim to centre hole
slot_len = R_OD - HOLE_D / 2.0 + 1.0
slot = (
    cq.Workplane("XY")
    .center((R_OD + HOLE_D / 2.0) / 2.0, 0)
    .rect(slot_len, SLOT_W)
    .extrude(THK * 2, both=True)
)
result = result.cut(slot)

# Retaining ears: 8 mm tall, projecting 10 mm inward from the rim, opposite each other.
# Ears sit on top of the disc? Retaining ears on a spool: tabs that stand up from the
# face to keep cable from falling off. Place them on one face at opposite sides.
ear_w = 10.0
for ang in (0.0, 180.0):
    ear = (
        cq.Workplane("XY")
        .workplane(offset=THK / 2.0)
        .center(R_OD - 2.5, 0)
        .rect(5.0, ear_w)
        .extrude(EAR_TALL)
        .rotate((0, 0, 0), (0, 0, 1), ang)
    )
    result = result.union(ear)

result = result.clean()
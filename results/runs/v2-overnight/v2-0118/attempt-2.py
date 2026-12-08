import cadquery as cq

# Joystick guard plate: 60 x 60 x 3 mm base plate
# - 34 mm centre hole for the stick
# - four M3 clearance holes (3.4 mm dia) on a 50 mm square
# - raised protective ring: 44 mm OD, 4 mm tall, 34 mm ID (matches centre hole)
# - two finger notches 14 mm wide x 6 mm deep on opposite edges
# - 1 mm chamfer on top faces so debris sheds off

PLATE = 60.0
THK = 3.0
CENTRE_D = 34.0
RING_OD = 44.0
RING_H = 4.0
M3_CLEAR_D = 3.4
BOLT_SQ = 50.0
NOTCH_W = 14.0
NOTCH_D = 6.0
CHAMFER = 1.0

# Base plate, bottom on Z=0
plate = cq.Workplane("XY").box(PLATE, PLATE, THK, centered=(True, True, False))

# Chamfer the top outer perimeter of the plate (debris shed)
plate = plate.edges(">Z").chamfer(CHAMFER)

# Raised ring around the stick, sitting on the plate top
ring = (
    cq.Workplane("XY")
    .workplane(offset=THK)
    .circle(RING_OD / 2)
    .circle(CENTRE_D / 2)
    .extrude(RING_H)
)

result = plate.union(ring)

# Chamfer the ring's top edges (outer and inner rims)
result = result.edges(">Z").chamfer(CHAMFER)

# 34 mm centre hole through plate and ring
result = result.cut(cq.Workplane("XY").circle(CENTRE_D / 2).extrude(THK + RING_H + 2))

# Four M3 clearance holes on a 50 mm square
result = (
    result.faces(">Z")
    .workplane(centerOption="CenterOfBoundBox")
    .pushPoints([(BOLT_SQ / 2, BOLT_SQ / 2),
                 (-BOLT_SQ / 2, BOLT_SQ / 2),
                 (BOLT_SQ / 2, -BOLT_SQ / 2),
                 (-BOLT_SQ / 2, -BOLT_SQ / 2)])
    .hole(M3_CLEAR_D)
)

# Two finger notches, 14 mm wide x 6 mm deep, on opposite (left/right) edges
for sx in (1, -1):
    notch = (
        cq.Workplane("XY")
        .box(NOTCH_D + 2, NOTCH_W, THK + 2)
        .translate((sx * (PLATE / 2 - NOTCH_D + (NOTCH_D + 2) / 2), 0, THK / 2))
    )
    result = result.cut(notch)

result = result.clean()
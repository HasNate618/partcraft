import cadquery as cq

# VESA adapter plate: 100x100 -> 75x75
# Plate: 100 x 100 x 6 mm, corners rounded R8 (vertical edges)
# Front face at z=0 (monitor side), back face at z=6 (arm side)
# 4x 4.5 mm clearance holes on 75 mm square (arms side screws through)
# 4x M4 heat-set insert holes (5.6 mm dia x 5 mm deep) on the outer square,
#   opened from the back face so the arm's M4 screws thread into them.
#   Placed at (+/-45, +/-45): the full +/-50 corner is consumed by the R8
#   corner rounds, so they sit on the outer square's diagonal, max inboard.
# 4x 12 mm tall, 10 mm dia standoffs on the back at (+/-25, +/-25) so cables
#   and the arm plate clear the wall.

PLATE = 100.0
THK = 6.0
CORNER_R = 8.0

CLEAR_D = 4.5
CLEAR_PCD = 75.0            # holes at +/-37.5
INSERT_D = 5.6              # pilot hole for M4 heat-set insert
INSERT_DEPTH = 5.0          # blind, leaves 1 mm skin on the front face
INSERT_POS = 45.0           # on the diagonal of the outer 100 mm square

STANDOFF_D = 10.0
STANDOFF_H = 12.0
STANDOFF_POS = 25.0

# Base plate with rounded corners
result = (
    cq.Workplane("XY")
    .box(PLATE, PLATE, THK, centered=(True, True, False))
    .edges("|Z")
    .fillet(CORNER_R)
)

# Standoffs on the back face
standoffs = (
    cq.Workplane("XY", origin=(0, 0, THK))
    .pushPoints([
        (STANDOFF_POS, STANDOFF_POS),
        (-STANDOFF_POS, STANDOFF_POS),
        (STANDOFF_POS, -STANDOFF_POS),
        (-STANDOFF_POS, -STANDOFF_POS),
    ])
    .circle(STANDOFF_D / 2)
    .extrude(STANDOFF_H)
)
result = result.union(standoffs)

# 4.5 mm clearance holes on the 75 mm square (through the plate)
clear_pts = [
    (CLEAR_PCD / 2, CLEAR_PCD / 2),
    (-CLEAR_PCD / 2, CLEAR_PCD / 2),
    (CLEAR_PCD / 2, -CLEAR_PCD / 2),
    (-CLEAR_PCD / 2, -CLEAR_PCD / 2),
]
clear_holes = (
    cq.Workplane("XY")
    .pushPoints(clear_pts)
    .circle(CLEAR_D / 2)
    .extrude(THK)
)
result = result.cut(clear_holes)

# M4 insert pockets on the outer square, blind from the back face
insert_pts = [
    (INSERT_POS, INSERT_POS),
    (-INSERT_POS, INSERT_POS),
    (INSERT_POS, -INSERT_POS),
    (-INSERT_POS, -INSERT_POS),
]
insert_holes = (
    cq.Workplane("XY", origin=(0, 0, THK - INSERT_DEPTH))
    .pushPoints(insert_pts)
    .circle(INSERT_D / 2)
    .extrude(INSERT_DEPTH)
)
result = result.cut(insert_holes)

print(result.val().isValid(), result.val().BoundingBox().zlen)
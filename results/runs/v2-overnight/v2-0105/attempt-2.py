import cadquery as cq
import math

# Flip-down microSD door for the side of a handheld.
# Units: mm. Device side plane = y=0; door sits outside at y>0.
# Hinge axis along X at (y=3.6, z=18). Door shown closed; detent dimples
# let it snap closed and flip-down-open (~60 deg) so it stays put.

# ---- bracket base plate (glues/screws to device side) ----
base = cq.Workplane("XY").box(24, 2, 16, centered=(True, False, False))  # x -12..12, y 0..2, z 0..16

# microSD slot opening through the base (14 x 2.2)
slot = cq.Workplane("XY").box(14, 4, 2.2, centered=(True, False, False)).translate((0, -1, 4))
base = base.cut(slot)

# two mounting screw holes
for sx in (-9.5, 9.5):
    hole = (cq.Workplane("XZ").circle(1.2).extrude(4)
            .translate((sx, 3, 8)))
    base = base.cut(hole)

# ---- hinge lugs (posts + rounded tops), embedded into base top ----
axis_y, axis_z = 3.6, 18.0
def lug(x0):
    post = cq.Workplane("XY").box(3, 5.8, 2.5, centered=(False, False, False)).translate((x0, 0, 15.5))
    top = (cq.Workplane("YZ").circle(2.2).extrude(3)
           .translate((x0, axis_y, axis_z)))
    return post.union(top)

lugs = lug(4.3).union(lug(-7.3))
# pin bores in lugs (0.9 r) - pin itself is r 1.0 so it fuses into lug walls
for x0 in (4.3, -7.3):
    bore = (cq.Workplane("YZ").circle(0.9).extrude(3)
            .translate((x0, axis_y, axis_z)))
    lugs = lugs.cut(bore)

# detent bump on inner face of +x lug (holds door in detent positions)
bump = cq.Workplane("XY").sphere(0.5).translate((4.65, axis_y, axis_z + 1.75))
lugs = lugs.union(bump)

# hinge pin, fused through both lugs (printed-in-place style)
pin = (cq.Workplane("YZ").circle(1.0).extrude(14.6)
       .translate((-7.3, axis_y, axis_z)))

# ---- door plate ----
door = cq.Workplane("XY").box(20, 1.6, 13.5, centered=(True, False, False)).translate((0, 2.0, 3.0))
# clearance notches around the lugs
for nx in (4.05, -7.6):
    notch = cq.Workplane("XY").box(3.55, 4.5, 2.5, centered=(False, False, False)).translate((nx, 1.5, 14.5))
    door = door.cut(notch)

# thumb tab at bottom edge to flip the door open
tab = cq.Workplane("XY").box(6, 1.4, 2.0, centered=(True, False, False)).translate((0, 3.6, 3.0))
door = door.union(tab)

# center knuckle on door, with running clearance around the pin
knuckle = (cq.Workplane("YZ").circle(2.2).extrude(8)
           .translate((-4, axis_y, axis_z)))
door = door.union(knuckle)
knuckle_bore = (cq.Workplane("YZ").circle(1.25).extrude(8)
                .translate((-4, axis_y, axis_z)))
door = door.cut(knuckle_bore)

# detent dimples on knuckle face at x=4: closed (top) and open (30 deg)
dimA = cq.Workplane("XY").sphere(0.55).translate((4.0, axis_y, axis_z + 1.75))
dimB = cq.Workplane("XY").sphere(0.55).translate(
    (4.0, axis_y + 1.75 * math.cos(math.radians(30)), axis_z + 1.75 * math.sin(math.radians(30))))
door = door.cut(dimA).cut(dimB)

# ---- assemble as one connected solid (door face contacts base face when closed) ----
result = base.union(lugs).union(pin).union(door)
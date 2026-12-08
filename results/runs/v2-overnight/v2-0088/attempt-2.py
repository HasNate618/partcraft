import cadquery as cq

# Ceiling mount plate for a 2.4 kg projector
# Plate: 120 x 120 x 6 mm, underside at z=0, top at z=6
# Slotted holes: 5 x 12 mm slots on a 100 mm square (centres at +/-50, +/-50), radial orientation
# Central boss: 20 mm dia, rises 15 mm above plate top, hemispherical ball socket + 6 mm stem hole
# Standoff legs: four 12 mm dia x 30 mm long legs; plate floats 10 mm below ceiling
#   (leg tops at z=36 are the ceiling contact plane, plate top at z=6 -> 10 mm air gap to ceiling)

plate = cq.Workplane("XY").box(120, 120, 6, centered=(True, True, False))

# Central boss for swivel ball
boss = cq.Workplane("XY").workplane(offset=6).circle(10).extrude(15)

# Four standoff legs at +/-40 mm (inboard of the bolt slots so they don't clash)
legs = (
    cq.Workplane("XY")
    .workplane(offset=6)
    .pushPoints([(40, 40), (-40, 40), (40, -40), (-40, -40)])
    .circle(6)
    .extrude(30)
)

result = plate.union(boss).union(legs)

# Slotted 5 x 12 mm holes on 100 mm square, slots oriented radially (45 deg)
slot_cutter = (
    cq.Workplane("XY")
    .workplane(offset=-1)
    .pushPoints([(50, 50), (-50, 50), (50, -50), (-50, -50)])
    .slot2D(12, 5, 45)
    .extrude(8)
)
result = result.cut(slot_cutter)

# Hemispherical ball socket (12 mm dia ball) in the boss top
socket = cq.Workplane("XY").sphere(6).translate((0, 0, 21))
result = result.cut(socket)

# 6 mm stem hole through boss and plate for the swivel ball stud
stem = cq.Workplane("XY").workplane(offset=-1).circle(3).extrude(24)
result = result.cut(stem)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)
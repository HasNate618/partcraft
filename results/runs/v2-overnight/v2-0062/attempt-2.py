import cadquery as cq

# Shoulder spacers: bore 6 mm + 0.4 mm clearance -> 6.4 mm bore, OD 12 mm
# Lengths 8, 15, 25 mm. Sleeve spacer: bore 8 mm + 0.4 mm -> 8.4 mm, OD 14 mm, 60 mm long.
# 1 mm chamfer on the outer edges at both ends of every part.

CLEARANCE = 0.4
CHAMFER = 1.0

def spacer(od, bore_nom, length):
    bore = bore_nom + CLEARANCE
    w = (
        cq.Workplane("XY")
        .circle(od / 2.0)
        .circle(bore / 2.0)
        .extrude(length)
    )
    # RadiusNthSelector(1) picks the largest-radius circular edges (the OD edges,
    # top and bottom), so only the outer ends get chamfered and the bore stays exact.
    w = w.edges(cq.selectors.RadiusNthSelector(1)).chamfer(CHAMFER)
    return w

s8  = spacer(12.0, 6.0, 8.0)
s15 = spacer(12.0, 6.0, 15.0)
s25 = spacer(12.0, 6.0, 25.0)
s60 = spacer(14.0, 8.0, 60.0)

# Lay the parts out side by side along X, all standing on Z = 0
s8  = s8.translate((0.0, 0.0, 0.0))
s15 = s15.translate((14.0, 0.0, 0.0))
s25 = s25.translate((28.0, 0.0, 0.0))
s60 = s60.translate((44.0, 0.0, 0.0))

# Join the four spacers into one connected solid with a thin 2 mm base plate
# (x from -8 to 52, y from -8 to 8, z from -2 to 0); spacers stand on top of it.
plate = (
    cq.Workplane("XY", origin=(22.0, 0.0, -2.0))
    .rect(60.0, 16.0)
    .extrude(2.0)
)

result = plate.union(s8).union(s15).union(s25).union(s60)
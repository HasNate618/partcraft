import cadquery as cq

# Frame outer dimensions
W = 200.0
H = 150.0
T = 3.0

# Central opening
OW = 160.0
OH = 110.0

# Build the flat frame plate
plate = cq.Workplane("XY").box(W, H, T, centered=(True, True, True))

# Central opening - cut through
opening = (
    cq.Workplane("XY")
    .box(OW, OH, T * 4, centered=(True, True, True))
)
frame = plate.cut(opening)

result = frame

# Report holes clarity
print("Frame:", W, H, T)
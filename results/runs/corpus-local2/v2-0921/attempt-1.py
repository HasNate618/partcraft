import cadquery as cq

LEG = 70.0        # leg length
WIDTH = 30.0      # leg width
PLATE = 5.0       # plate thickness
GUSSET_LEG = 25.0 # right-triangle leg length of gusset
GUSSET_T = 4.0    # gusset thickness

# Horizontal leg: outer corner at origin, extending along +X
horizontal = cq.Workplane("XY").box(LEG, WIDTH, PLATE, centered=False)

# Vertical leg: outer corner at origin, extending along +Z
vertical = cq.Workplane("XY").box(PLATE, WIDTH, LEG, centered=False)

bracket = horizontal.union(vertical)

# Right-triangle gusset welded into the inner corner, 4 mm thick, centred across the width
y_outer = WIDTH / 2 + GUSSET_T / 2   # 17 -> gusset spans y = 13..17
gusset = (
    cq.Workplane("XZ", origin=(0, y_outer, 0))
    .polyline([
        (PLATE, PLATE),
        (PLATE + GUSSET_LEG, PLATE),
        (PLATE, PLATE + GUSSET_LEG),
    ])
    .close()
    .extrude(GUSSET_T)   # extrudes along -Y, into y = 13..17
)

result = bracket.union(gusset)
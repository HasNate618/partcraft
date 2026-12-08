import cadquery as cq

# Snap-on DIN rail clip for 35 mm top-hat rail (TS35), PETG
# Base plate 45 x 30 x 6 mm, two M3 counterbored holes 25 mm apart
# C-hook: 38 mm opening, 12 mm wrap around rail lip,
# right-hand spring arm 1.5 mm thick x 20 mm long (full clip width)

PLATE_L = 45.0      # X
PLATE_W = 30.0      # Y
PLATE_T = 6.0       # Z (thick enough for 3 mm counterbore)

OPENING = 38.0      # clear width between hook inner faces
WRAP = 12.0         # hook wall height above plate (wraps rail lip)
WALL = 3.0          # fixed hook wall thickness
ARM_T = 1.5         # spring arm thickness
CLIP_W = 20.0       # hook width along rail axis (Y) = spring arm length
LIP_T = 2.5         # retaining lip thickness at top of hook
LIP_IN = 3.0        # how far each lip reaches inward over the rail

half_open = OPENING / 2.0            # 19
fixed_out = half_open + WALL         # 22
arm_out = half_open + ARM_T          # 20.5
top_z = PLATE_T + WRAP               # 18
lip_bot = top_z - LIP_T              # 15.5
tip_x = half_open - LIP_IN           # 16

# C-hook cross-section in XZ plane (x, z), fixed wall left, spring arm right
pts = [
    (-fixed_out, PLATE_T),
    (-fixed_out, top_z),
    (-tip_x, top_z),
    (-tip_x, lip_bot + 1.0),      # snap lead-in chamfer on lip tip
    (-tip_x - 1.0, lip_bot),
    (-half_open, lip_bot),
    (-half_open, PLATE_T),
    (half_open, PLATE_T),
    (half_open, lip_bot),
    (tip_x + 1.0, lip_bot),
    (tip_x, lip_bot + 1.0),
    (tip_x, top_z),
    (arm_out, top_z),
    (arm_out, PLATE_T),
]

hook = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(CLIP_W)               # extrudes along -Y
    .translate((0, CLIP_W / 2.0, 0))
)

plate = cq.Workplane("XY").box(PLATE_L, PLATE_W, PLATE_T, centered=(True, True, False))

result = plate.union(hook)

# Two M3 counterbored holes, 25 mm apart on the plate centreline
HOLE_D = 3.4       # M3 clearance
CB_D = 6.5         # counterbore for M3 socket head
CB_DEPTH = 3.0
for x in (-12.5, 12.5):
    result = result.cut(
        cq.Workplane("XY").center(x, 0).circle(HOLE_D / 2.0).extrude(PLATE_T + 2)
    )
    result = result.cut(
        cq.Workplane("XY", origin=(0, 0, PLATE_T - CB_DEPTH))
        .center(x, 0)
        .circle(CB_D / 2.0)
        .extrude(CB_DEPTH + 1)
    )

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)
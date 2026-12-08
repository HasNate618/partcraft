import cadquery as cq

PLATE_T = 6.0
half_open = 19.0
fixed_out = 22.0
arm_out = 20.5
top_z = 18.0
lip_bot = 15.5
tip_x = 16.0
CLIP_W = 20.0

pts = [
    (-fixed_out, PLATE_T),
    (-fixed_out, top_z),
    (-tip_x, top_z),
    (-tip_x, lip_bot + 1.0),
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
    .extrude(CLIP_W)
    .translate((0, CLIP_W / 2.0, 0))
)
plate = cq.Workplane("XY").box(45, 30, PLATE_T, centered=(True, True, False))
result = plate.union(hook)
print("hook valid:", hook.val().isValid())
print("union valid:", result.val().isValid())
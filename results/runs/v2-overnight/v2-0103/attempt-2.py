import cadquery as cq
import math

# Thumbstick guard - screws over a gamepad joystick base with two M3 screws.
# Assumed base: circular boss, two M3 mounting holes on a 34 mm bolt circle,
# stick shaft ~10 mm dia, stick stands ~12-15 mm proud of the base.
# All dimensions in mm.

flange_od = 52.0   # flange sits on top of the joystick base
flange_t  = 4.0
wall_od   = 46.0   # outer protective wall
wall_id   = 42.0   # 2 mm wall thickness
wall_h    = 18.0   # wall height above flange -> taller than the stick
boss_id   = 18.0   # central opening: 10 mm stick tilts freely inside
boss_od   = 26.0
boss_h    = 10.0
spoke_w   = 5.0    # spokes tie the central boss to the outer wall
spoke_t   = 3.0
hole_d    = 20.0   # stick passes through the flange and tilts in the cavity
bc_r      = 17.0   # bolt-circle radius (two M3 screws at 45 deg / 225 deg)
screw_d   = 3.4    # M3 clearance
cb_d      = 6.5    # counterbore for socket-head / pan-head M3
cb_depth  = 2.0

# Flange plate
flange = cq.Workplane("XY").circle(flange_od / 2).extrude(flange_t)

# Outer protective wall (chamfered top edges for printing/handling)
wall = (
    cq.Workplane("XY", origin=(0, 0, flange_t))
    .circle(wall_od / 2).circle(wall_id / 2).extrude(wall_h)
    .edges(">Z").chamfer(0.8)
)

# Central boss ring around the stick
boss = (
    cq.Workplane("XY", origin=(0, 0, flange_t))
    .circle(boss_od / 2).circle(boss_id / 2).extrude(boss_h)
)

# Two crossing bars -> four spokes; they merge into the wall and boss
bars = (
    cq.Workplane("XY", origin=(0, 0, flange_t))
    .box(wall_id + 2, spoke_w, spoke_t, centered=(True, True, False))
    .union(
        cq.Workplane("XY", origin=(0, 0, flange_t))
        .box(spoke_w, wall_id + 2, spoke_t, centered=(True, True, False))
    )
)

result = flange.union(wall).union(boss).union(bars)

# Central stick opening through the flange
result = result.cut(
    cq.Workplane("XY", origin=(0, 0, -1)).circle(hole_d / 2).extrude(flange_t + 2)
)

# Two M3 screw holes with counterbores, placed in the gaps between spokes
for ang in (45, 225):
    x = bc_r * math.cos(math.radians(ang))
    y = bc_r * math.sin(math.radians(ang))
    result = result.cut(
        cq.Workplane("XY", origin=(x, y, -1)).circle(screw_d / 2).extrude(flange_t + 2)
    )
    result = result.cut(
        cq.Workplane("XY", origin=(x, y, flange_t - cb_depth))
        .circle(cb_d / 2).extrude(cb_depth + 1)
    )

print(result.val().isValid())
import cadquery as cq
from cadquery import Vector

BALL_D = 15.0
STEM_R = 5.0
BEND_R = 15.0
T = 6.0
HOOK_PROJ = 70.0

ball_c_z = T + HOOK_PROJ - BALL_D / 2.0
ball_c_y = BEND_R
stem_top = ball_c_z - BEND_R
mid_y = BEND_R - BEND_R * 0.70711
mid_z = stem_top + BEND_R * 0.70711

path = (
    cq.Workplane("YZ")
    .moveTo(0.0, 1.0)
    .lineTo(0.0, stem_top)
    .threePointArc((mid_y, mid_z), (ball_c_y, ball_c_z))
)

profile = cq.Workplane("XY", origin=(0.0, 0.0, 1.0)).circle(STEM_R)
tube = profile.sweep(path.val(), makeSolid=True).val()

ball = cq.Solid.makeSphere(BALL_D / 2.0, Vector(0.0, ball_c_y, ball_c_z))
root = cq.Solid.makeCone(10.0, STEM_R, 10.0, Vector(0.0, 0.0, T), Vector(0.0, 0.0, 1.0))

hook = tube.fuse(ball)
hook2 = hook.fuse(root)
print("tube solids", len(tube.Solids()), "hook solids", len(hook2.Solids()))
result = hook2
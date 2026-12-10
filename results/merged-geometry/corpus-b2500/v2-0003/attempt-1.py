import cadquery as cq
from cadquery import Vector

# ---------------- parameters (mm) ----------------
W = 400.0          # backplate length
H = 60.0           # backplate height
T = 6.0            # backplate thickness
R_END = H / 2.0    # full-round ends

HOOK_PROJ = 70.0   # projection from plate front face to extreme point
BALL_D = 15.0      # ball tip diameter
STEM_R = 5.0       # hook stem radius
BEND_R = 15.0      # upturn bend radius
HOOK_X = [-150.0, -50.0, 50.0, 150.0]

# ---------------- backplate: stadium profile, 0..T in Z ----------------
plate = (
    cq.Workplane("XY")
    .moveTo(-(W / 2.0 - R_END), -R_END)
    .lineTo(W / 2.0 - R_END, -R_END)
    .threePointArc((W / 2.0, 0.0), (W / 2.0 - R_END, R_END))
    .lineTo(-(W / 2.0 - R_END), R_END)
    .threePointArc((-W / 2.0, 0.0), (-(W / 2.0 - R_END), -R_END))
    .close()
    .extrude(T)
)

# ---------------- one hook (built at x = 0) ----------------
# extreme point of the part sits at z = T + HOOK_PROJ
ball_c_z = T + HOOK_PROJ - BALL_D / 2.0      # 68.5
ball_c_y = BEND_R                            # 15.0
stem_top = ball_c_z - BEND_R                 # 53.5
mid_y = BEND_R - BEND_R * 0.70711            # 45 deg point of the bend
mid_z = stem_top + BEND_R * 0.70711

path = (
    cq.Workplane("YZ")
    .moveTo(0.0, 1.0)                                  # start inside the plate
    .lineTo(0.0, stem_top)
    .threePointArc((mid_y, mid_z), (ball_c_y, ball_c_z))
)

profile = cq.Workplane("XY", origin=(0.0, 0.0, 1.0)).circle(STEM_R)
tube = profile.sweep(path.val(), makeSolid=True).val()

ball = cq.Solid.makeSphere(BALL_D / 2.0, Vector(0.0, ball_c_y, ball_c_z))
root = cq.Solid.makeCone(10.0, STEM_R, 10.0, Vector(0.0, 0.0, T), Vector(0.0, 0.0, 1.0))
hook = tube.fuse(ball).fuse(root)

result = plate.val()
for x in HOOK_X:
    result = result.fuse(hook.translate(Vector(x, 0.0, 0.0)))

# ---------------- countersunk screw holes, 350 mm apart ----------------
for x in (175.0, -175.0):
    thru = cq.Solid.makeCylinder(2.5, 8.0, Vector(x, 0.0, -1.0), Vector(0.0, 0.0, 1.0))
    csk = cq.Solid.makeCone(2.5, 6.0, 3.5, Vector(x, 0.0, 3.5), Vector(0.0, 0.0, 1.0))
    result = result.cut(thru).cut(csk)

result = result.clean()
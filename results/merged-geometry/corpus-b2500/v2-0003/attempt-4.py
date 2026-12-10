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

BALL_R = BALL_D / 2.0
ball_c_z = T + HOOK_PROJ - BALL_R      # 68.5
ball_c_y = BEND_R                     # 15.0
stem_top = ball_c_z - BEND_R          # 53.5  (start of the bend)

# ---------------- backplate: stadium profile, extruded 0..T in Z ----------------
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

# ---------------- one hook (built at x = 0), from primitives ----------------
# straight stem along +Z, starting just inside the plate
stem = cq.Solid.makeCylinder(STEM_R, stem_top + 1.5 + 1.0,
                             Vector(0, 0, -1.0), Vector(0, 0, 1))

# 90 deg bend: revolve a disc about the X-parallel axis at (y=BEND_R, z=stem_top)
bend = (
    cq.Workplane("XY", origin=(0, 0, stem_top))
    .circle(STEM_R)
    .revolve(-90.0, (0, BEND_R, stem_top), (1, BEND_R, stem_top))
    .val()
)

ball = cq.Solid.makeSphere(BALL_R, Vector(0, ball_c_y, ball_c_z))

# tapered root boss blending into the backplate face
root = cq.Solid.makeCone(9.5, STEM_R, 10.5, Vector(0, 0, T - 0.5), Vector(0, 0, 1))

hook = stem.fuse(bend).fuse(ball).fuse(root)

# ---------------- assemble ----------------
result = plate.val()
for x in HOOK_X:
    result = result.fuse(hook.translate(Vector(x, 0, 0)))

# ---------------- countersunk screw holes 350 mm apart ----------------
for x in (175.0, -175.0):
    thru = cq.Solid.makeCylinder(2.5, 8.0, Vector(x, 0, -1.0), Vector(0, 0, 1))
    csk = cq.Solid.makeCone(2.5, 6.0, 3.5, Vector(x, 0, 3.5), Vector(0, 0, 1))
    result = result.cut(thru).cut(csk)

result = result.clean()
print("solids:", len(result.Solids()), "bbox:", result.BoundingBox())
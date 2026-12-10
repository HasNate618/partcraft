import cadquery as cq
import math

# A-frame "cradle" guitar stand: guitar body bottom sits in an inclined V-seat,
# its back rests against a 12 deg leaning backrest.
th = math.radians(12.0)
sn, cs, tn = math.sin(th), math.cos(th), math.tan(th)
Z0 = 45.0          # crook height
BASE_T = 12.0

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .polyline([(-62, -75), (62, -75), (96, 76), (-96, 76)])
    .close()
    .extrude(BASE_T)
    .edges("|Z").fillet(18)
    .faces(">Z").edges().chamfer(2.5)
)

# ---------------- cradle boot ----------------
cradle = (
    cq.Workplane("XY")
    .box(144, 72, 62, centered=(True, False, False))
    .translate((0, -10, 0))
)
seat_cut = (
    cq.Workplane("XY")
    .box(400, 400, 140, centered=(True, True, False))
    .rotate((0, 0, 0), (1, 0, 0), 12)
    .translate((0, 0, Z0))
)
cradle = cradle.cut(seat_cut)

# ---------------- seat rails (guitar body rests on these) ----------------
rl = []
for x in (-52.0, 52.0):
    r = (
        cq.Workplane("XY")
        .box(12, 58, 14, centered=(True, False, False))
        .edges("|Y").fillet(3.0)
        .translate((x, 0, -5))
        .rotate((0, 0, 0), (1, 0, 0), 12)
        .translate((0, 0, Z0))
    )
    rl.append(r)
rails = rl[0].union(rl[1])

# ---------------- leaning backrest ----------------
back = (
    cq.Workplane("XZ")
    .polyline([(-72, -42), (72, -42), (58, 192), (-58, 192)])
    .close()
    .extrude(11, both=True)
    .edges("|Y").fillet(10)
    .rotate((0, 0, 0), (1, 0, 0), 12)
    .translate((0, -11 * cs, Z0 - 11 * sn))
)

result = base.union(cradle).union(rails).union(back).clean()
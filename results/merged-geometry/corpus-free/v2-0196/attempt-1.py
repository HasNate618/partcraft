import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
PLATE_W, PLATE_H, PLATE_T = 30.0, 100.0, 8.0
HOLE_D, HOLE_SP = 5.0, 75.0
SEC = 8.0                      # square bar section
ARM_L, ARM_ANG, HOOK_L = 50.0, 20.0, 15.0
RIB_T = 4.0
Z0 = -10.0                     # arm root centre height on the wall face

# ---------------- back plate ----------------
plate = (cq.Workplane("XY")
         .box(PLATE_W, PLATE_T, PLATE_H)
         .translate((0, -PLATE_T / 2.0, 0)))      # y from -8 (wall) to 0
plate = plate.edges().fillet(2.0)

for zc in (HOLE_SP / 2.0, -HOLE_SP / 2.0):
    tool = cq.Solid.makeCylinder(HOLE_D / 2.0, 40.0,
                                 cq.Vector(0, 12, zc), cq.Vector(0, -1, 0))
    plate = plate.cut(tool)

# ---------------- arm + upturned hook ----------------
a = math.radians(ARM_ANG)
d = (math.cos(a), math.sin(a))          # arm axis direction in (y,z)
n = (-math.sin(a), math.cos(a))         # left normal
h = SEC / 2.0

P0 = (0.0, Z0)                                        # root at wall face
P1 = (P0[0] + ARM_L * d[0], P0[1] + ARM_L * d[1])     # arm end
P2 = (P1[0], P1[1] + HOOK_L)                          # hook tip (straight up)
A = (P0[0] - 5.0 * d[0], P0[1] - 5.0 * d[1])          # root pushed into plate


def z_at_y(p, dv, y):
    return p[1] + (y - p[0]) / dv[0] * dv[1]


root_out = (A[0] - h * n[0], A[1] - h * n[1])
root_in = (A[0] + h * n[0], A[1] + h * n[1])
miter_out = (P1[0] + h, z_at_y(root_out, d, P1[0] + h))
miter_in = (P1[0] - h, z_at_y(root_in, d, P1[0] - h))

pts = [root_out, miter_out,
       (P1[0] + h, P2[1]), (P1[0] - h, P2[1]),
       miter_in, root_in]

arm = (cq.Workplane("YZ")
       .polyline(pts).close()
       .extrude(SEC)
       .translate((-h, 0, 0)))          # centre the bar on the mid plane
arm = arm.edges().fillet(1.5)

# ---------------- brace rib underneath the arm ----------------
R1 = (-5.0, -33.0)      # in the back plate, above the lower screw hole
R2 = (28.0, 1.0)        # buried inside the arm
R3 = (-5.0, -12.0)      # in the back plate, just under the arm root
rib = (cq.Workplane("YZ")
       .polyline([R1, R2, R3]).close()
       .extrude(RIB_T)
       .translate((-RIB_T / 2.0, 0, 0)))
rib = rib.edges().fillet(1.0)

# ---------------- combine ----------------
base = plate.union(arm).union(rib)
body = base
for r in (1.0, 0.8, 0.6, 0.4):
    try:
        body = base.edges().fillet(r)
        break
    except Exception:
        body = base

result = body.val() if hasattr(body, "val") else body
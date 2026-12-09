import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BASE_W, BASE_D, BASE_T = 300.0, 260.0, 10.0
R_IN   = 40.0                 # cradle inner radius
WALL   = 6.0                  # wall thickness
R_OUT  = R_IN + WALL          # 46
LEG_H  = 180.0                # front legs above base top
TOP_Z  = BASE_T + LEG_H       # 190
CR_Y0, CR_Y1 = -130.0, -55.0  # cradle trough depth (front-back)
ARC_CZ = 50.0                 # cradle arc centre height
PAD    = 15.0                 # padded contact thickness
PAD_TOP = 90.0                # pads stop here on the legs

# ---------------- base ----------------
base = cq.Workplane("XY").box(BASE_W, BASE_D, BASE_T, centered=(True, True, False))

# ---------------- front cradle (U trough, 6 mm walls) ----------------
cradle = (cq.Workplane("XY")
          .workplane(offset=4.0)
          .center(0.0, (CR_Y0 + CR_Y1) / 2.0)
          .rect(2.0 * R_OUT, CR_Y1 - CR_Y0)
          .extrude(TOP_Z - 4.0))

# rounded saddle cavity : cylinder r40 + straight walls above the arc centre
cav_cyl = (cq.Workplane("XZ", origin=(0.0, CR_Y1, ARC_CZ))
           .circle(R_IN)
           .extrude(CR_Y1 - CR_Y0))
cav_box = (cq.Workplane("XY")
           .workplane(offset=ARC_CZ)
           .center(0.0, (CR_Y0 + CR_Y1) / 2.0)
           .rect(2.0 * R_IN, CR_Y1 - CR_Y0)
           .extrude(TOP_Z + 20.0 - ARC_CZ))
cradle = cradle.cut(cav_cyl).cut(cav_box)

# ---------------- 15 mm pads lining the cradle ----------------
cradle_pad = (cq.Workplane("XZ", origin=(0.0, CR_Y1 - 5.0, 0.0))
              .moveTo(-(R_IN - PAD), ARC_CZ)
              .threePointArc((0.0, ARC_CZ - (R_IN - PAD)), (R_IN - PAD, ARC_CZ))
              .lineTo(R_IN - PAD, PAD_TOP)
              .lineTo(R_IN + 1.0, PAD_TOP)
              .lineTo(R_IN + 1.0, ARC_CZ)
              .threePointArc((0.0, ARC_CZ - (R_IN + 1.0)), (-(R_IN + 1.0), ARC_CZ))
              .lineTo(-(R_IN + 1.0), PAD_TOP)
              .lineTo(-(R_IN - PAD), PAD_TOP)
              .close()
              .extrude(65.0))

# ---------------- rear support arm, 25 deg, 120 mm tall ----------------
tilt = math.radians(25.0)
h    = 120.0                      # vertical height
run  = h * math.tan(tilt)         # horizontal run
dz   = WALL
dhor = dz / math.cos(tilt)        # horizontal thickness for 6 mm wall
y0   = 65.0                       # front face at base top
zb   = 4.0                        # extend into base for a solid union
yf_b = y0 - (BASE_T - zb) * math.tan(tilt)
yb_b = yf_b + dhor

arm = (cq.Workplane("YZ", origin=(-60.0, 0.0, 0.0))
       .moveTo(yf_b, zb)
       .lineTo(yb_b, zb)
       .lineTo(y0 + dhor + run, BASE_T + h)
       .lineTo(y0 + run, BASE_T + h)
       .close()
       .extrude(120.0))

# ---------------- 15 mm pad on the front of the rear arm ----------------
dx_, dzz = math.sin(tilt), math.cos(tilt)     # arm axis direction
nx_, nzz = -math.cos(tilt), math.sin(tilt)    # outward normal of front face
L = h / math.cos(tilt)
s2 = L - 8.0
s1 = s2 - 45.0

def face_pt(s):
    return (y0 + s * dx_, BASE_T + s * dzz)

def pad_pt(s, o):
    p = face_pt(s)
    return (p[0] + o * nx_, p[1] + o * nzz)

A1, B1 = pad_pt(s1, -1.0), pad_pt(s1, PAD)
A2, B2 = pad_pt(s2, -1.0), pad_pt(s2, PAD)

arm_pad = (cq.Workplane("YZ", origin=(-50.0, 0.0, 0.0))
           .moveTo(*A1).lineTo(*A2).lineTo(*B2).lineTo(*B1)
           .close()
           .extrude(100.0))

# ---------------- assemble ----------------
part = base.union(cradle).union(cradle_pad).union(arm).union(arm_pad)

# ---------------- 20 mm feet recesses in the base underside ----------------
for sx in (-1.0, 1.0):
    for sy in (-1.0, 1.0):
        part = part.cut(cq.Workplane("XY")
                        .center(sx * 120.0, sy * 100.0)
                        .circle(10.0)
                        .extrude(5.0))

result = part.clean()
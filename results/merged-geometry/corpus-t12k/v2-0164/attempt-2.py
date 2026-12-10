import cadquery as cq
import math

# ---------------- parameters -------------------------------------
BASE_L, BASE_W, BASE_T = 80.0, 35.0, 5.0     # base plate
ARM_RISE = 25.0                              # arm height above base top
ARM_TH   = 4.0                               # arm thickness (X)
ARM_PITCH = 40.0                             # arm centre to centre
ARM_TOP  = BASE_T + ARM_RISE                 # 30 mm overall height
LEAN     = 10.0                              # inward lean of the inner face
NOTCH_W, NOTCH_D = 12.0, 10.0                # nose cut-out

x_in0  = ARM_PITCH / 2 - ARM_TH / 2          # 18
x_out0 = ARM_PITCH / 2 + ARM_TH / 2          # 22

# concentric arcs through the base corner, leaning inward by LEAN at the top
theta_t = 2 * math.atan(LEAN / ARM_RISE)     # ~43.6 deg
r_in    = ARM_RISE / math.sin(theta_t)       # ~36.25
r_out   = r_in + ARM_TH
cx, cz  = x_in0 - r_in, BASE_T
theta_e = math.radians(62.0)

def P(r, a):
    return (cx + r * math.cos(a), cz + r * math.sin(a))

p_in0  = P(r_in, 0.0)
p_in_m = P(r_in, theta_e / 2)
p_in_e = P(r_in, theta_e)
p_ou_e = P(r_out, theta_e)
p_ou_m = P(r_out, theta_e / 2)
p_ou0  = P(r_out, 0.0)

# ---------------- one curved arm ---------------------------------
arm = (cq.Workplane("XZ")
       .moveTo(*p_in0)
       .threePointArc(p_in_m, p_in_e)
       .lineTo(*p_ou_e)
       .threePointArc(p_ou_m, p_ou0)
       .close()
       .extrude(BASE_W / 2, both=True))

# trim the arm flat at the overall height
arm = arm.cut(cq.Workplane("XY").box(200, 200, 100, centered=(True, True, False))
              .translate((0, 0, ARM_TOP)))

# ---------------- body ------------------------------------------
base = cq.Workplane("XY").box(BASE_L, BASE_W, BASE_T, centered=(True, True, False))

body = base.union(arm).union(arm.mirror("YZ"))

# nose cut-out: 12 mm wide, 10 mm deep from the front edge, through the plate
notch = (cq.Workplane("XY")
         .box(NOTCH_W, NOTCH_D + 3.0, BASE_T + 6.0)
         .translate((0, BASE_W / 2 - NOTCH_D + (NOTCH_D + 3.0) / 2, BASE_T / 2)))
body = body.cut(notch)

# ---------------- soften every edge ------------------------------
body = body.edges().fillet(1.2)

result = body
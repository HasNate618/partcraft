import cadquery as cq
from math import sin, cos, radians, pi

# ---------------- parameters (mm)
W        = 230.0      # overall width
BASE_D   = 140.0      # base plate depth
BASE_T   = 15.0       # base plate thickness
LEDGE_D  = 30.0       # book ledge depth
LEDGE_H  = 10.0       # book ledge height
PANEL_L  = 180.0      # back panel length (along its face)
PANEL_T  = 4.0        # back panel thickness
TILT     = 15.0       # back panel rake (deg from vertical)
ARM_R    = 2.5        # page-holding arm radius (5 mm dia)
ARM_X    = 78.0       # page-holding arm x offset (+/-)
ARM_BACK = 6.2        # arm stand-off behind the panel
ARM_TOP  = 175.0      # panel-frame height of the over-the-top U turn
ARM_A0   = 168.0      # panel-frame height where the arm enters the panel

# ---------------- panel frame: a = along panel (up), b = out through back face
th = radians(TILT)
UY, UZ = sin(th), cos(th)      # panel up direction (y,z)
NY, NZ = cos(th), -sin(th)     # panel back normal  (y,z)
OY, OZ = -8.0, 14.0            # panel bottom centre (sunk 1 mm into base)

def g(a, b):
    """panel-frame (a,b) -> global (y,z)"""
    return (OY + UY * a + NY * b, OZ + UZ * a + NZ * b)

# ---------------- one-piece body: base plate + ledge + raked back panel
A = (-BASE_D, 0.0)
B = (-BASE_D, BASE_T + LEDGE_H)
C = (-BASE_D + LEDGE_D, BASE_T + LEDGE_H)
D = (-BASE_D + LEDGE_D, BASE_T)
E = g(0.5, -PANEL_T / 2.0)          # panel front face meets base top
F = g(PANEL_L, -PANEL_T / 2.0)      # panel top, front corner
G = g(PANEL_L, PANEL_T / 2.0)       # panel top, back corner
H = g(1.572, PANEL_T / 2.0)         # panel back face meets base top
I = (0.0, BASE_T)
J = (0.0, 0.0)

body = (cq.Workplane("YZ")
        .polyline([A, B, C, D, E, F, G, H, I, J]).close()
        .extrude(W / 2.0, both=True))

# ---------------- page-holding arm path (planar, expressed in panel frame)
def arc(cx, cy, r0, r1, t0, t1, n):
    out = []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        r = r0 + (r1 - r0) * i / n
        out.append((cx + r * cos(t), cy + r * sin(t)))
    return out

p  = [(ARM_A0, 0.0), (ARM_A0, 2.2)]                              # buried in panel
p += arc(ARM_A0 + 4.0, 2.2, 4.0, 4.0, pi, pi / 2.0, 6)[1:]       # elbow upward
p += [(ARM_TOP, ARM_BACK)]                                       # rise behind panel
p += arc(ARM_TOP, 0.0, ARM_BACK, ARM_BACK, pi / 2.0, -pi / 2.0, 12)[1:]  # over top
p += [(167.0, -ARM_BACK)]                                        # down the front
p += arc(167.0, -ARM_BACK - 5.0, 5.0, 2.5,
         pi / 2.0, pi / 2.0 + 1.5 * pi, 18)[1:]                  # curled tip

def make_arm(sign):
    pts3 = [cq.Vector(sign * ARM_X, *g(a, b)) for a, b in p]
    spine = cq.Wire.assembleEdges([
        cq.Edge.makeSpline(pts3, tangents=[cq.Vector(0, NY, NZ),
                                           cq.Vector(0, NY, NZ)])])
    prof = cq.Workplane(cq.Plane(origin=pts3[0], xDir=cq.Vector(1, 0, 0),
                                 normal=cq.Vector(0, NY, NZ))).circle(ARM_R)
    return prof.sweep(spine, isFrenet=False)

arm_r = make_arm(1.0)
print("arm valid:", arm_r.val().isValid(), "vol:", arm_r.val().Volume())

result = body.union(arm_r).union(make_arm(-1.0)).clean()
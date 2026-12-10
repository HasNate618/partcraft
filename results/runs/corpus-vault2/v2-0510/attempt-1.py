import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 90.0     # overall width  (Y)
BASE_D   = 55.0     # base depth    (X)
BASE_T   = 6.0      # base thickness
LIP_T    = 8.0      # front lip thickness (X)
LIP_H    = 18.0     # lip top height (12 above base top)
TROUGH   = 13.0     # gap lip inner face -> backrest front face at base top
LEAN     = 25.0     # backrest recline from vertical (deg)
REST_T   = 7.0      # backrest thickness (horizontal)
REST_H   = 72.0     # backrest height above base top
NOTCH_W  = 20.0     # charging-cable notch width

tan      = math.tan(math.radians(LEAN))
x0       = LIP_T + TROUGH              # backrest front face at base top
x_rear0  = x0 + REST_T                 # backrest rear face at base top
z_top    = BASE_T + REST_H
x_front_top = x0 + REST_H * tan
x_rear_top  = x_rear0 + REST_H * tan

# ---------------- side profile (XZ), extruded across the width ----------
pts = [
    (0.0, 0.0),
    (BASE_D, 0.0),
    (BASE_D, BASE_T),
    (x_rear0, BASE_T),
    (x_rear_top, z_top),
    (x_front_top, z_top),
    (x0, BASE_T),
    (LIP_T, BASE_T),
    (LIP_T, LIP_H),
    (0.0, LIP_H),
]

body = cq.Workplane("XZ").polyline(pts).close().extrude(W / 2.0, both=True)

# ---------------- charging cable notch through the lip ------------------
notch = (
    cq.Workplane("XY")
    .box(LIP_T + 6, NOTCH_W, LIP_H - BASE_T + 4, centered=False)
    .translate((-3.0, -NOTCH_W / 2.0, BASE_T - 1.0))
)
body = body.cut(notch)

# ---------------- soften the outer corners ------------------------------
body = (
    body.edges("|Z")
    .filter(lambda e: abs(e.Center().x) < 1e-6 or abs(e.Center().x - BASE_D) < 1e-6)
    .fillet(6.0)
)

# rounded top of the backrest
body = (
    body.edges("|Y")
    .filter(lambda e: e.Center().z > z_top - 1e-3)
    .fillet(3.0)
)

result = body
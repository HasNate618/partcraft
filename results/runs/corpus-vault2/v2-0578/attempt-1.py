import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BASE_W  = 80.0     # base width  (x)
BASE_D  = 90.0     # base depth  (y)
BASE_T  = 6.0      # base plate thickness
LIP_H   = 12.0     # front lip height above the base
LIP_D   = 6.0      # front lip depth
ANGLE   = 60.0     # phone lean angle from horizontal (deg)
PHONE_T = 10.0     # phone thickness incl. case
FIN_T   = 8.0      # back support fin thickness
FIN_H   = 100.0    # fin height above the base

COT   = 1.0 / math.tan(math.radians(ANGLE))   # cot(60 deg) = 0.57735
Y0    = LIP_D + PHONE_T                       # 16.0 : foot of inclined face
Y_TOP = Y0 + FIN_H * COT                      # 73.73: front edge of fin top

# ---- base plate, top face at z = 0 ----
base = (cq.Workplane("XY")
        .box(BASE_W, BASE_D, BASE_T, centered=(True, True, True))
        .translate((0.0, BASE_D / 2.0, -BASE_T / 2.0)))

# ---- front lip, full width, catches the bottom edge of the phone ----
lip = (cq.Workplane("XY")
       .box(BASE_W, LIP_D, LIP_H, centered=(True, True, True))
       .translate((0.0, LIP_D / 2.0, LIP_H / 2.0)))

# ---- back support fin: trapezoid profile in the YZ plane, extruded in x ----
fin = (cq.Workplane("YZ")
       .polyline([(Y0, 0.0), (BASE_D, 0.0), (BASE_D, FIN_H), (Y_TOP, FIN_H)])
       .close()
       .extrude(FIN_T)
       .translate((-FIN_T / 2.0, 0.0, 0.0)))

part = base.union(lip).union(fin)
result = part.translate((0.0, 0.0, BASE_T))   # sit on the print bed
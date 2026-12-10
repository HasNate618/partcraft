import cadquery as cq
from math import tan, radians, cos

# ---------------- parameters (mm) ----------------
W        = 190.0    # overall width  (fits iPad up to 10.9" landscape / any portrait)
BASE_T   = 6.0      # base plate thickness
BASE_D   = 108.0    # base depth (Y)
LIP_D    = 16.0     # front lip thickness in Y
LIP_H    = 22.0     # front lip height above base top
TILT     = 20.0     # lean angle from vertical
T_REF    = 10.0     # tablet thickness the back rest is set for (iPad + slim case)
REST_T   = 6.0      # back-rest plate thickness (normal to incline)
REST_TOP = 150.0    # Z of the back-rest top

t  = tan(radians(TILT))
c  = cos(radians(TILT))
y0 = LIP_D + T_REF        # back-rest front face at base level (26.0)
dy = REST_T / c           # horizontal thickness of the inclined plate

# ---------------- base plate ----------------
base = cq.Workplane("XY").box(W, BASE_D, BASE_T, centered=(True, False, False))

# ---------------- front lip (catches the tablet's bottom edge) ----------------
lip = (cq.Workplane("XY")
       .box(W, LIP_D, LIP_H, centered=(True, False, False))
       .translate((0, 0, BASE_T)))

# ---------------- inclined back rest ----------------
zs = REST_TOP - BASE_T
pts = [(y0,                     BASE_T),
       (y0 + zs * t,            REST_TOP),
       (y0 + dy + zs * t,       REST_TOP),
       (y0 + dy,                BASE_T)]
rest = cq.Workplane("YZ").polyline(pts).close().extrude(W / 2.0, both=True)

part = base.union(lip).union(rest)

# ---------------- fillets ----------------
# front vertical corners (base + lip)
part = part.edges("|Z").filter(lambda e: e.Center().y < 1.0).fillet(12.0)
# rear vertical corners of the base
part = part.edges("|Z").filter(lambda e: e.Center().y > BASE_D - 1.0).fillet(8.0)
# top edges of the front lip
part = (part.edges("|X")
        .filter(lambda e: e.Center().z > BASE_T + LIP_H - 0.1 and e.Center().y < 20.0)
        .fillet(3.0))
# top edges of the back rest
part = part.edges("|X").filter(lambda e: e.Center().z > REST_TOP - 0.1).fillet(2.5)
# back rest / base junction
part = (part.edges("|X")
        .filter(lambda e: abs(e.Center().z - BASE_T) < 0.1 and 30.0 < e.Center().y < 40.0)
        .fillet(4.0))

# ---------------- charging cable notch in the lip ----------------
notch = (cq.Workplane("XY")
         .box(16.0, LIP_D + 2.0, 14.0, centered=(True, False, False))
         .translate((0, -1.0, BASE_T)))
part = part.cut(notch)

# ---------------- recesses for rubber feet in the bottom ----------------
for sx in (-1.0, 1.0):
    for py in (24.0, 88.0):
        pad = cq.Workplane("XY").circle(6.0).extrude(1.2).translate((sx * 68.0, py, 0))
        part = part.cut(pad)

result = part
import cadquery as cq
import math

W = 70.0            # overall width  (X)
D = 54.0            # base depth front-to-back (Y)
T = 6.0             # body wall thickness
BASE_H = 6.0        # base plate / tray floor height
LIP_T = 6.0         # front lip thickness
LIP_H = 8.0         # front lip height above tray floor
FOOT_Y = 16.0       # backrest front face at tray-floor level
BACK_H = 65.0       # backrest height above tray floor
RAKE = math.radians(20.0)
t20 = math.tan(RAKE)
c20 = math.cos(RAKE)

# ---------------- base plate + front lip ----------------
base = cq.Workplane("XY").box(W, D, BASE_H, centered=(True, False, False))
lip = cq.Workplane("XY").box(W, LIP_T, BASE_H + LIP_H, centered=(True, False, False))
body = base.union(lip)

# vertical corner fillets
body = body.edges("|Z").fillet(5.0)

# ---------------- backrest (raked 20 deg) ----------------
yf0 = FOOT_Y - BASE_H * t20           # front face at z = 0
yf1 = FOOT_Y + BACK_H * t20           # front face at z = BASE_H + BACK_H
zt = BASE_H + BACK_H
off = T / c20                         # horizontal offset of parallel back face

prof = [(yf0, 0.0), (yf1, zt), (yf1 + off, zt), (yf0 + off, 0.0)]
back = (cq.Workplane("YZ").polyline(prof).close().extrude(W / 2.0, both=True))

# soften backrest before union
back = back.edges(">Z").fillet(2.5)
body = body.union(back)

# ---------------- tray floor cove & lip rim ----------------
body = body.faces(">Z").edges().fillet(1.5)

# ---------------- drain holes ----------------
for x in (-20.0, 0.0, 20.0):
    hole = cq.Workplane("XY").center(x, 10.5).circle(2.0).extrude(BASE_H)
    body = body.cut(hole)

result = body
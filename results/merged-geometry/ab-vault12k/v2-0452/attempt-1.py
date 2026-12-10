import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 150.0    # overall width
DEPTH    = 90.0     # base depth
BASE_T   = 5.0      # base plate / wall thickness
LIP_T    = 5.0      # front lip thickness
LIP_H    = 10.0     # front lip height above base top
BR_LEN   = 130.0    # backrest length along the slope
BR_T     = 6.0      # backrest thickness
ANG      = 70.0     # backrest angle from the base plane
GUS_T    = 4.0      # side gusset thickness
DEV_T    = 8.0      # design e-reader thickness (sets lip <-> backrest gap)

a  = math.radians(ANG)
ca, sa = math.cos(a), math.sin(a)      # up-slope direction (Y,Z)
na, nz = sa, -ca                       # rearward normal of backrest front face

# backrest front face passes through (y_f, BASE_T)
y_f = LIP_T + DEV_T / sa
F0  = (y_f, BASE_T)                                  # front face @ base top
F1  = (y_f + ca * BR_LEN, BASE_T + sa * BR_LEN)      # front face @ top
B1  = (F1[0] + na * BR_T, F1[1] + nz * BR_T)         # back face @ top
B0  = (y_f + na * BR_T, BASE_T + nz * BR_T)
s_b = (BASE_T - B0[1]) / sa
yb  = B0[0] + ca * s_b                               # back face @ base top

# ---------------- main body: base + lip + backrest ----------------
profile = [
    (0.0, 0.0),
    (DEPTH, 0.0),
    (DEPTH, BASE_T),
    (yb, BASE_T),
    B1,
    F1,
    F0,
    (LIP_T, BASE_T),
    (LIP_T, BASE_T + LIP_H),
    (0.0, BASE_T + LIP_H),
]

body = (cq.Workplane("YZ")
        .polyline(profile).close()
        .extrude(W)
        .translate((-W / 2.0, 0.0, 0.0)))

# rounded top edge of the backrest
body = body.edges("|X").filter(lambda e: e.Center().z > 120.0).fillet(2.5)
# soften the front lip's top edges
body = body.edges("|X").filter(lambda e: abs(e.Center().z - (BASE_T + LIP_H)) < 0.5).fillet(2.0)

# ---------------- 4 mm side gussets (A-frame braces) ----------------
g_top = (yb + ca * 118.0, BASE_T + sa * 118.0)
gusset = (cq.Workplane("YZ")
          .polyline([(yb, BASE_T), g_top, (DEPTH, BASE_T)]).close()
          .extrude(GUS_T))
body = body.union(gusset.translate((-W / 2.0, 0.0, 0.0)))
body = body.union(gusset.translate((W / 2.0 - GUS_T, 0.0, 0.0)))

# ---------------- two 5 mm cable slots through the base ----------------
for cx in (-25.0, 25.0):
    body = body.cut(cq.Workplane("XY").box(5.0, 7.6, 7.0).translate((cx, 9.4, 2.5)))

result = body
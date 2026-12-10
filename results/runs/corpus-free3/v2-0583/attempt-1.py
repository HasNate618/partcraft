import cadquery as cq

# ---------------- parameters (mm) ----------------
L    = 200.0   # length of one segment (runs vertically on the wall)
W    = 38.0    # overall width across the wall
D    = 22.0    # depth out from the wall
t    = 2.4     # wall thickness
GAP  = 8.0     # front cable-loading slot (max cable dia ~7.5)
LIP  = 1.8     # lip thickness at the slot edge
EAR_T = 3.2    # mounting ear thickness
EAR_R = 5.5
HOLE  = 2.2    # 4.4 mm screw hole (M4)

yl  = (W - GAP) / 2.0      # 15.0 -> left lip inner edge
yr  = W - yl               # 23.0 -> right lip inner edge
xr  = D - LIP              # lip root plane
run = yl - t               # horizontal run of the 45 deg lead-in ramp

# profile: X = distance out from the wall, Y = across the wall
pts = [
    (0.0,   0.0),          # back plate, left outer
    (D,     0.0),          # left outer face -> front
    (D,     yl),           # front face, left flange
    (xr,    yl),           # lip edge (thin, retains cables)
    (xr - run, t),         # 45 deg lead-in ramp down to left wall
    (t,     t),            # inner back-left corner
    (t,     W - t),        # along inner back plate
    (xr - run, W - t),     # 45 deg lead-in ramp, right side
    (xr,    yr),           # right lip edge
    (D,     yr),           # front face, right flange
    (D,     W),            # front-right outer corner
    (0.0,   W),            # back-right outer corner
]

body = cq.Workplane("XY").polyline(pts).close().extrude(L)

# ---------------- wall mounting ears + screw holes ----------------
for yc, zc in ((-3.5, 40.0), (W + 3.5, 160.0)):
    body = body.union(cq.Workplane("YZ").center(yc, zc).circle(EAR_R).extrude(EAR_T))
    body = body.cut(cq.Workplane("YZ").center(yc, zc).circle(HOLE).extrude(6.0))

result = body
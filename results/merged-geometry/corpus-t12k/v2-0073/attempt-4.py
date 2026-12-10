import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
GAP   = 55.0   # clear opening that straddles the cubicle panel (fits panels up to ~55 thick)
PT    = 6.0    # top plate / back leg thickness
W     = 34.0   # width of the hook
LEG   = 72.0   # how far the back leg drops behind the panel
ARM_Z = -34.0  # height of the hook-arm's top face, below the panel top
ARM_T = 8.0    # arm thickness (the load bearing bar)
REACH = 66.0   # how far the hook sticks out in front of the panel face
TIP_X = 59.5   # inner face of the upturned tip
TIP_Z = -12.0  # top of the upturned tip

# ---------------- sharp side profile ----------------
# x = depth (panel front face x=0, panel top z=0), z = height.  All corners are 90 deg.
pts = [
    (GAP + PT, -LEG),          # 0  back leg, bottom outer
    (GAP + PT, PT),            # 1  back leg, top outer
    (-9.0, PT),                # 2  front lip of the top plate
    (-9.0, ARM_Z),             # 3  front leg, outer face down to the arm
    (-TIP_X, ARM_Z),           # 4  arm top face
    (-TIP_X, TIP_Z),           # 5  tip, back face
    (-REACH, TIP_Z),           # 6  tip, top face
    (-REACH, ARM_Z - ARM_T),   # 7  tip / arm, front face
    (0.0, ARM_Z - ARM_T),      # 8  arm underside
    (0.0, 0.0),                # 9  panel front-top corner
    (GAP, 0.0),                # 10 panel back-top corner
    (GAP, -LEG),               # 11 back leg, bottom inner
]
rads = [3.0, 4.0, 4.0, 6.0, 4.0, 2.5, 3.0, 5.0, 3.0, 0.0, 0.0, 2.5]

# ---------------- rounded profile (explicit tangent arcs) ----------------
n = len(pts)
P_in, P_out, MID = [], [], []
for i in range(n):
    V, A, B = pts[i], pts[i - 1], pts[(i + 1) % n]
    d1 = (V[0] - A[0], V[1] - A[1]); L1 = math.hypot(*d1)
    d1 = (d1[0] / L1, d1[1] / L1)
    d2 = (B[0] - V[0], B[1] - V[1]); L2 = math.hypot(*d2)
    d2 = (d2[0] / L2, d2[1] / L2)
    r = rads[i]
    cross = d1[0] * d2[1] - d1[1] * d2[0]      # >0 left turn (convex) for a CCW outline
    nrm = (-d1[1], d1[0]) if cross > 0 else (d1[1], -d1[0])
    t = r                                       # 90 deg corners -> tangent offset = r
    p_in = (V[0] - d1[0] * t, V[1] - d1[1] * t)
    p_out = (V[0] + d2[0] * t, V[1] + d2[1] * t)
    C = (p_in[0] + nrm[0] * r, p_in[1] + nrm[1] * r)
    mid = (C[0] + (V[0] - C[0]) / math.sqrt(2.0), C[1] + (V[1] - C[1]) / math.sqrt(2.0))
    P_in.append(p_in); P_out.append(p_out); MID.append(mid)

wp = None
for i in range(n):
    if wp is None:
        wp = cq.Workplane("XZ").moveTo(*P_in[i])
    if rads[i] > 0:
        wp = wp.threePointArc(MID[i], P_out[i])
    j = (i + 1) % n
    if j == 0:
        wp = wp.close()
    else:
        wp = wp.lineTo(*P_in[j])

result = wp.extrude(W).translate((0.0, W / 2.0, 0.0))
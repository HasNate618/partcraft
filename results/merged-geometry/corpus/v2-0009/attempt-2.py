import cadquery as cq

# ---------------- Big-mug coaster ----------------
OD = 122.0          # overall diameter
H = 10.0            # overall thickness
POCKET_D = 102.0    # well diameter -> 10 mm rim, swallows bases up to ~100 mm
POCKET_DEPTH = 4.0  # well depth: mug base sits 4 mm below the rim
GZ0, GZ1, GD = 3.6, 6.4, 1.0   # grip groove on the outer wall
F_BOT, F_TOP, F_RIM, F_FLOOR = 2.0, 1.5, 1.2, 1.2

R = OD / 2.0
r = POCKET_D / 2.0
ZF = H - POCKET_DEPTH      # well floor height -> 6 mm solid material under the mug
S = 0.70710678             # cos(45)

# arc midpoints for the four rounded corners of the revolved section
b_mid = (R - F_BOT + F_BOT * S, F_BOT - F_BOT * S)             # bottom outer edge
t_mid = (R - F_TOP + F_TOP * S, H - F_TOP + F_TOP * S)         # rim outer edge
i_mid = (r + F_RIM - F_RIM * S, H - F_RIM + F_RIM * S)         # rim inner edge
f_mid = (r + F_FLOOR - F_FLOOR * S, ZF + F_FLOOR - F_FLOOR * S)  # well floor corner

prof = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(R - F_BOT, 0.0)
    .threePointArc(b_mid, (R, F_BOT))
    .lineTo(R, GZ0)                       # outer wall
    .lineTo(R - GD, (GZ0 + GZ1) / 2.0)    # self-supporting grip groove
    .lineTo(R, GZ1)
    .lineTo(R, H - F_TOP)
    .threePointArc(t_mid, (R - F_TOP, H))
    .lineTo(r + F_RIM, H)                 # flat rim top
    .threePointArc(i_mid, (r, H - F_RIM))
    .lineTo(r, ZF + F_FLOOR)              # well wall
    .threePointArc(f_mid, (r + F_FLOOR, ZF))
    .lineTo(0.0, ZF)                      # well floor
    .close()
)

result = prof.revolve(360.0, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
import math
import cadquery as cq

# ---------------- dimensions (mm) ----------------
HF        = 12.0    # half of overall width -> 24 mm long
RF        = 15.5    # flange outer radius (31 mm OD)
RB        = 13.0    # body radius
R_GROOVE  = 10.5    # groove seat radius (21 mm dia)
GROOVE_HW = 4.5     # groove half width at body surface
FLAT_HW   = 1.5     # half length of the flat groove bottom
SEAT_R    = 1.2     # fillet radius of the cord seat
R_BORE    = 3.0     # 6 mm axle bore
Z_RIM     = 10.0    # axial position where flange rim starts (2 mm rim band)
Z_CONE    = 6.5     # body cylinder ends here, cone runs out to the flange
CH_RIM    = 0.8     # rim edge chamfer
CH_BORE   = 0.6     # bore edge chamfer

# ---------- cord-seat fillet geometry (lower corner, z<0) ----------
A = (RB, -GROOVE_HW)              # outer end of the lower groove flank
C1 = (R_GROOVE, -FLAT_HW)         # sharp groove-bottom corner
ux, uy = C1[0] - A[0], C1[1] - A[1]
L = math.hypot(ux, uy)
ux, uy = ux / L, uy / L           # unit vector along flank, outward -> inward
nx, ny = uy, -ux                  # unit normal pointing into the open groove

Ox = R_GROOVE + SEAT_R                     # fillet centre radius
Oy = (SEAT_R - SEAT_R * nx) * uy / ux - FLAT_HW + SEAT_R * ny
T1 = (R_GROOVE, Oy)                        # tangency on flat groove bottom
T2 = (Ox - SEAT_R * nx, Oy - SEAT_R * ny)  # tangency on flank
a1 = math.atan2(T1[1] - Oy, T1[0] - Ox)
a2 = math.atan2(T2[1] - Oy, T2[0] - Ox)
am = 0.5 * (a1 + a2)
MID = (Ox + SEAT_R * math.cos(am), Oy + SEAT_R * math.sin(am))

T1l, T2l, MIDl = T1, T2, MID
T1u = (T1[0], -T1[1])
T2u = (T2[0], -T2[1])
MIDu = (MID[0], -MID[1])

# ---------------- closed revolved profile (x = radius, y = axial) ----------------
pts = [
    (R_BORE, -HF + CH_BORE),        # bore wall above bottom chamfer
    (R_BORE + CH_BORE, -HF),        # bore chamfer
    (RF - CH_RIM, -HF),             # bottom face
    (RF, -HF + CH_RIM),             # rim chamfer
    (RF, -Z_RIM),                   # flange rim
    (RB, -Z_CONE),                  # 45 deg cone under the flange
    (RB, -GROOVE_HW),               # body wall
    T2l,                            # start of lower seat fillet
]
wp = cq.Workplane("XZ").moveTo(*pts[0])
for p in pts[1:]:
    wp = wp.lineTo(*p)
wp = wp.threePointArc(MIDl, T1l)    # rounded groove bottom, lower
wp = wp.lineTo(*T1u)                # flat bottom of the groove
wp = wp.threePointArc(MIDu, T2u)    # rounded groove bottom, upper
for p in [(RB, GROOVE_HW), (RB, Z_CONE), (RF, Z_RIM),
          (RF, HF - CH_RIM), (RF - CH_RIM, HF), (R_BORE + CH_BORE, HF),
          (R_BORE, HF - CH_BORE)]:
    wp = wp.lineTo(*p)
wp = wp.close()

result = wp.revolve(360, (0, 0, 0), (0, 0, 1))
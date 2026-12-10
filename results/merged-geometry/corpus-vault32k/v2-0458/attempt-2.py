import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W, H            = 260.0, 200.0     # overall width / height
BASE_T, BASE_D  = 10.0, 100.0      # base plate thickness / depth
LEDGE           = 40.0             # ledge depth in front of panel
PANEL_T, TILT   = 5.0, 20.0        # panel thickness / angle from vertical
F               = 4.0              # fillet radius
CLIP_W          = 25.0             # clip width
CLIP_T          = 8.0              # clip thickness
CLIP_H          = 15.0             # clip height above ledge
CLIP_X          = 95.0             # clip centre offset
LEAN            = 28.0             # clip lean from vertical

t  = math.radians(TILT)
ct, st, tt = math.cos(t), math.sin(t), math.tan(t)
rise = H - BASE_T
off  = PANEL_T / ct

# ---------------- base plate ----------------
base = cq.Workplane("XY").box(W, BASE_D, BASE_T, centered=(True, False, False))
base = base.edges("|Z").fillet(F)
base = base.edges("|X").fillet(F)

# ---------------- back panel (ledge fillet built into the profile) ----------------
td = F / math.tan(math.radians(55.0))
cx, cz = LEDGE - td, BASE_T + F
pD  = (cx, 0.0)
pE  = (LEDGE + off - BASE_T * tt, 0.0)
pFp = (LEDGE + off + rise * tt, H)
pG  = (LEDGE + rise * tt, H)
pB  = (cx + F * ct, cz - F * st)
pM  = (cx + F * math.cos(math.radians(-55.0)), cz + F * math.sin(math.radians(-55.0)))
pP  = (cx, BASE_T)

panel = (cq.Workplane("YZ")
         .moveTo(*pD).lineTo(*pE).lineTo(*pFp).lineTo(*pG).lineTo(*pB)
         .threePointArc(pM, pP).close()
         .extrude(W / 2.0, both=True))
panel = panel.faces(">Z").edges("<Y").fillet(F)

# ---------------- page clips ----------------
# book face plane (25 mm thick book) : through (13.40, 10), 20 deg from vertical
bx, bz = 13.40, BASE_T
n = (-ct, st)                       # unit normal of that plane, pointing forward
# inner surface: circular arc through iA, 0.30 mm in front of book face at Z=22.1
Zg = 22.10
Tg = (bx + (Zg - bz) * tt + 0.30 * n[0], Zg + 0.30 * n[1])
iA = (10.50, BASE_T)
v  = (iA[0] - Tg[0], iA[1] - Tg[1])
R  = (v[0] ** 2 + v[1] ** 2) / (2.0 * (v[0] * n[0] + v[1] * n[1]))
Ci = (Tg[0] + R * n[0], Tg[1] + R * n[1])

al = math.radians(LEAN)
sal, cal = math.sin(al), math.cos(al)
oC = (iA[0] - CLIP_T / cal, BASE_T)                 # outer face base point

zt = BASE_T + CLIP_H
# point on the inner arc at the top of the tab (sharp corner before rounding)
yt = Ci[0] + math.sqrt(R * R - (zt - Ci[1]) ** 2)
r  = 3.0                                            # tip round radius
# --- rounding at the top/back corner -------------------------------------
Cc1 = (Ci[0] + math.sqrt((R - r) ** 2 - (zt - r - Ci[1]) ** 2), zt - r)
a1 = math.degrees(math.atan2(zt - Cc1[1], 0.0))                     # 90
a2 = math.degrees(math.atan2((Ci[1] + R * (Cc1[1] - Ci[1]) / (R - r)) - Cc1[1],
                             (Ci[0] + R * (Cc1[0] - Ci[0]) / (R - r)) - Cc1[0]))
P1a = (Cc1[0], zt)                                                  # on top edge
P1b = (Ci[0] + R * (Cc1[0] - Ci[0]) / (R - r), Ci[1] + R * (Cc1[1] - Ci[1]) / (R - r))
P1m = (Cc1[0] + r * math.cos(math.radians((a1 + a2) / 2.0)),
       Cc1[1] + r * math.sin(math.radians((a1 + a2) / 2.0)))
# --- rounding at the top/front corner ------------------------------------
oD = (yt - CLIP_T / cal, zt)
t2 = r / math.tan(math.radians((180.0 - LEAN) / 2.0))
P2a = (oD[0] + t2, zt)                                              # on top edge
P2b = (oD[0] + t2 * -sal, oD[1] + t2 * -cal)                        # on outer face
Cc2 = (P2a[0], zt - r)
P2m = (Cc2[0] + r * math.cos(math.radians((90.0 + math.degrees(math.atan2(P2b[1] - Cc2[1], P2b[0] - Cc2[0]))) / 2.0)),
       Cc2[1] + r * math.sin(math.radians((90.0 + math.degrees(math.atan2(P2b[1] - Cc2[1], P2b[0] - Cc2[0]))) / 2.0)))

z_bot = 8.0
iP1 = (iA[0], z_bot)
oP1 = (oC[0], z_bot)

clip = (cq.Workplane("YZ")
        .moveTo(*iP1)
        .lineTo(*iA)
        .threePointArc((Ci[0] + R * math.cos(math.radians((math.degrees(math.atan2(iA[1]-Ci[1], iA[0]-Ci[0])) + a2) / 2.0)),
                        Ci[1] + R * math.sin(math.radians((math.degrees(math.atan2(iA[1]-Ci[1], iA[0]-Ci[0])) + a2) / 2.0))),
                       P1b)
        .threePointArc(P1m, P1a)
        .lineTo(*P2a)
        .threePointArc(P2m, P2b)
        .lineTo(*oC)
        .lineTo(*oP1)
        .close()
        .extrude(CLIP_W))
clip_r = clip.translate((CLIP_X - CLIP_W / 2.0, 0, 0))
clip_l = clip.translate((-CLIP_X - CLIP_W / 2.0, 0, 0))

result = base.union(panel).union(clip_r).union(clip_l)
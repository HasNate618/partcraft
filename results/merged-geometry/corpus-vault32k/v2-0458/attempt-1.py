import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 260.0        # overall width
H        = 200.0        # overall height
BASE_T   = 10.0         # base plate thickness
BASE_D   = 100.0        # base plate depth
LEDGE    = 40.0         # usable ledge depth in front of the panel
PANEL_T  = 5.0          # back panel thickness
TILT     = 20.0         # panel angle from vertical (deg)
F        = 4.0          # fillet radius

CLIP_W   = 25.0         # clip width (X)
CLIP_T   = 8.0          # clip thickness
CLIP_H   = 15.0         # clip height above the ledge
CLIP_X   = 95.0         # clip centre offset from centre line

t  = math.radians(TILT)
ct, st, tt = math.cos(t), math.sin(t), math.tan(t)
rise = H - BASE_T
off  = PANEL_T / ct

# ---------------- base plate ----------------
base = (cq.Workplane("XY")
        .moveTo(0.0, BASE_D / 2.0)
        .rect(W, BASE_D)
        .vertices().fillet(F)
        .extrude(BASE_T))
base = base.edges("|X").fillet(F)

# ---------------- back panel (ledge fillet built into profile) ----------------
td  = F / math.tan(math.radians(55.0))     # tangent distance, 110 deg corner
cx  = LEDGE - td
cz  = BASE_T + F
pD  = (cx, 0.0)
pE  = (LEDGE + off - BASE_T * tt, 0.0)
pFp = (LEDGE + off + rise * tt, H)
pG  = (LEDGE + rise * tt, H)
pB  = (cx + F * ct, cz - F * st)           # fillet tangency on panel face
pM  = (cx + F * math.cos(math.radians(-55.0)), cz + F * math.sin(math.radians(-55.0)))
pP  = (cx, BASE_T)                         # fillet tangency on ledge

panel = (cq.Workplane("YZ")
         .moveTo(*pD).lineTo(*pE).lineTo(*pFp).lineTo(*pG).lineTo(*pB)
         .threePointArc(pM, pP)
         .close()
         .extrude(W / 2.0, both=True))
panel = panel.faces(">Z").edges("<Y").fillet(F)

# ---------------- page clips (leaning, concave inner face) ----------------
a     = math.radians(22.0)
z_top = BASE_T + CLIP_H                    # 25
iA    = (12.36, BASE_T)                    # 0.3 mm grip on a 25 mm thick book
iB    = (iA[0] + CLIP_H * math.tan(a), z_top)
oC    = (iA[0] - CLIP_T / math.cos(a), BASE_T)
oD    = (iB[0] - CLIP_T / math.cos(a), z_top)

chord = math.hypot(iB[0] - iA[0], iB[1] - iA[1])
ux, uz = (iB[0] - iA[0]) / chord, (iB[1] - iA[1]) / chord
mx = (iA[0] + iB[0]) / 2.0 - 1.2 * uz
mz = (iA[1] + iB[1]) / 2.0 + 1.2 * ux

z_bot = 5.0
iP1 = (iA[0] - (BASE_T - z_bot) * (ux / uz), z_bot)
oC2 = (oC[0] - (BASE_T - z_bot) * math.tan(a), z_bot)

clip = (cq.Workplane("YZ")
        .moveTo(*iP1)
        .lineTo(*iA)
        .threePointArc((mx, mz), iB)
        .lineTo(*oD)
        .lineTo(*oC2)
        .close()
        .vertices(">Z").fillet(F)
        .extrude(CLIP_W))
clip_r = clip.translate((CLIP_X - CLIP_W / 2.0, 0, 0))
clip_l = clip.translate((-CLIP_X - CLIP_W / 2.0, 0, 0))

result = base.union(panel).union(clip_r).union(clip_l)
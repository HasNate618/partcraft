import cadquery as cq
from math import cos, tan, radians

# ---------------- parameters (mm) ----------------
HEX_AF   = 14.0                              # hex head across flats
HEX_R    = HEX_AF / 2 / cos(radians(30))     # hex circumradius (8.083)
HEX_H    = 6.0                               # head height

FLANGE_D = 16.0                              # sealing flange OD
FLANGE_T = 1.5                               # flange thickness

PITCH    = 1.5                               # M12 x 1.5
D_MAJOR  = 12.0
D_MINOR  = 10.16                             # core dia of M12x1.5
THREAD_L = 10.0
LEAD_CH  = 1.0                               # lead-in chamfer

SOCK_AF  = 5.0                               # blind hex socket across flats
SOCK_R   = SOCK_AF / 2 / cos(radians(30))
SOCK_D   = 3.5                               # socket depth

Z_FLANGE = HEX_H                             # 6.0
Z_THREAD = HEX_H + FLANGE_T                  # 7.5
Z_TIP    = Z_THREAD + THREAD_L               # 17.5

r_min = D_MINOR / 2.0                        # 5.08
r_maj = D_MAJOR / 2.0                        # 6.00
crest_w = PITCH / 8.0                        # 0.1875
root_w  = 1.25                               # trapezoid root width at r=5.0

# ---------------- hex head (bed face at z=0, print head-down) ------------
head = cq.Workplane("XY").polygon(6, 2 * HEX_R).extrude(HEX_H)

# ---------------- sealing flange ---------------------------------------
flange = (cq.Workplane("XY").workplane(offset=Z_FLANGE)
          .circle(FLANGE_D / 2).extrude(FLANGE_T))

# ---------------- thread core ------------------------------------------
core = (cq.Workplane("XY").workplane(offset=Z_THREAD)
        .circle(r_min).extrude(THREAD_L))

# ---------------- helical thread (M12 x 1.5, 60 deg form) ---------------
helix = cq.Wire.makeHelix(pitch=PITCH, height=THREAD_L, radius=r_min,
                          center=(0, 0, 0))
thread = (cq.Workplane("XZ")
          .moveTo(r_min - 0.08, -root_w / 2)
          .lineTo(r_maj, -crest_w / 2)
          .lineTo(r_maj, crest_w / 2)
          .lineTo(r_min - 0.08, root_w / 2)
          .close()
          .sweep(helix, isFrenet=True)
          .translate((0, 0, Z_THREAD)))

body = head.union(flange).union(core).union(thread)

# ---------------- 1 mm x 45 deg lead-in chamfer at thread start ---------
zc = Z_TIP - LEAD_CH
cutter = (cq.Workplane("XY").workplane(offset=zc)
          .circle(r_maj + 1.0).extrude(LEAD_CH)
          .cut(cq.Workplane("XY").workplane(offset=zc)
               .circle(r_maj)
               .workplane(offset=LEAD_CH)
               .circle(r_maj - LEAD_CH)
               .loft()))
body = body.cut(cutter)

# ---------------- blind 5 mm hex socket in head face --------------------
socket = cq.Workplane("XY").polygon(6, 2 * SOCK_R).extrude(SOCK_D)
body = body.cut(socket)

result = body.clean()
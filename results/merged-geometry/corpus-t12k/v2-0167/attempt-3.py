import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
H          = 22.0    # overall height
WALL       = 4.0     # ring wall thickness
R_IN_BOT   = 115.0   # 230 mm inner diameter (bottom of bore)
R_IN_TOP   = 126.0   # inner surface at the top
R_OUT_BOT  = R_IN_BOT + WALL      # 119 -> outer cone, 130 (260 mm) at the top
R_OUT_TOP  = R_IN_TOP + WALL      # 130 -> 260 mm outer diameter at the top
Z_FLANGE   = 5.0     # base flange thickness
R_FLANGE   = 145.0   # 290 mm = 260 + 2*15 (flange 15 mm outward)
Z_LIP      = 16.0    # 6 mm tall lip starts here (top of lip = 22)
R_LIP_MAX  = 132.5   # lip protrudes ~6 mm outward from the wall (127 @ z=16)
SLOT_W     = 8.0     # bag-tuck slot width
SLOT_DEPTH = 12.0    # depth of the slot from the top edge

# outer wall cone: r(z) = R_OUT_BOT + 0.5*z  (119 @ 0  -> 130 @ 22)
def r_out(z):
    return R_OUT_BOT + (R_OUT_TOP - R_OUT_BOT) * z / H

def r_in(z):
    return R_IN_BOT + (R_IN_TOP - R_IN_BOT) * z / H

# ---------------- revolved cross section ----------------
pts = [
    (R_IN_BOT, 0.0),                 # bore, bottom
    (R_IN_TOP, H),                   # inner cone up to the top face
    (131.0, H),                      # top face (inside the lip)
    (R_LIP_MAX, H - 1.0),            # chamfered rim edge (no knife edge)
    (r_out(Z_LIP), Z_LIP),           # 45 deg self-supporting underside of the lip
    (122.94, 7.89),                  # outer wall cone down to the flange fillet
    (123.03, 5.95),                  # r2 fillet where the wall meets the flange
    (124.73, Z_FLANGE),              # fillet tangent on the flange top face
    (R_FLANGE, Z_FLANGE),            # flange top face, 15 mm outward
    (R_FLANGE, 2.0),                 # flange outer wall
    (R_FLANGE - 2.0, 0.0),           # chamfer on the flange bottom edge
]

prof = cq.Workplane("XZ").moveTo(*pts[0])
for p in pts[1:]:
    prof = prof.lineTo(*p)
body = prof.close().revolve(360.0, (0, 0, 0), (0, 1, 0))

# ---------------- four 8 mm bag-tuck slots, evenly spaced ----------------
z_top = H + 2.0
z_ctr = z_top - (SLOT_DEPTH + 2.0) / 2.0
for i in range(4):
    ang = 45.0 + 90.0 * i
    cut = (cq.Workplane("XY")
           .box(60.0, SLOT_W, SLOT_DEPTH + 2.0)
           .translate((135.0, 0.0, z_ctr))
           .rotate((0, 0, 0), (0, 0, 1), ang))
    body = body.cut(cut)

result = body
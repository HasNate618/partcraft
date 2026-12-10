import cadquery as cq
import math

# ---------------- Freezer bag holder ("bag-in-bin" fill stand) ----------------
# Open-top tapered bin.  A quart/gallon freezer bag is dropped in, the zip
# strip is folded back over the rim flange, the raised rim lip hooks the bag
# edge so the mouth stays wide open while you fill / seal it.

H_BODY   = 173.0     # top of the straight wall
H_FLARE  = 180.0     # top of the flare / rim flange surface
H_TOP    = 184.0     # top of the retention lip
W_BOT, D_BOT = 160.0, 90.0      # outer footprint at z = 0
W_WALL, D_WALL = 176.0, 106.0   # outer wall at the start of the flare
W_FLARE, D_FLARE = 186.0, 116.0 # outer edge of the rim flange (45 deg underside)
R_OUT    = 12.0      # outer corner radius
R_IN     = 9.0       # inner corner radius
T_WALL   = 3.0       # wall thickness
T_FLOOR  = 4.0       # floor thickness
FLARE    = (W_FLARE - W_WALL) / 2.0   # 5 mm run  -> 45 deg overhang

# inner (cavity) sizes
W_IN_BOT, D_IN_BOT = W_BOT - 2*T_WALL, D_BOT - 2*T_WALL
W_IN_TOP, D_IN_TOP = W_WALL - 2*T_WALL, D_WALL - 2*T_WALL

def rrect(w, d, z):
    return (cq.Workplane("XY").workplane(offset=z)
            .rect(w, d))

# ---- outer shell: footprint -> wall -> 45 deg flare -> flange top ----------
outer = (cq.Workplane("XY")
         .rect(W_BOT, D_BOT)
         .workplane(offset=H_BODY).rect(W_WALL, D_WALL)
         .workplane(offset=H_FLARE - H_BODY).rect(W_FLARE, D_FLARE)
         .loft())

# ---- rim lip: thin upstand at the outer edge of the flange -----------------
lip = (cq.Workplane("XY").workplane(offset=H_FLARE - 2.0)
       .rect(W_FLARE, D_FLARE)
       .workplane(offset=(H_TOP - H_FLARE) + 2.0).rect(W_FLARE, D_FLARE)
       .loft()
       .faces(">Z").workplane(origin=(0, 0, 0), invert=True)
       .rect(W_FLARE - 2*2.5, D_FLARE - 2*2.5)
       .cutBlind(-(H_TOP - H_FLARE + 2.0)))

body = outer.union(lip)

# ---- cavity ----------------------------------------------------------------
cavity = (cq.Workplane("XY").workplane(offset=T_FLOOR)
          .rect(W_IN_BOT, D_IN_BOT)
          .workplane(offset=H_TOP - T_FLOOR + 10.0).rect(W_IN_TOP + 1.0, D_IN_TOP + 1.0)
          .loft())
body = body.cut(cavity)

# ---- bag-corner relief notches in the lip (grab / seam tuck) ---------------
for sx in (-1, 1):
    for sy in (-1, 1):
        nx = sx * (W_FLARE/2 - 6.0)
        ny = sy * (D_FLARE/2 - 6.0)
        notch = (cq.Workplane("XY").workplane(offset=H_FLARE - 0.5)
                 .box(22, 22, 12).translate((nx, ny, 0)))
        body = body.cut(notch)

result = body
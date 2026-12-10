import cadquery as cq

# ---------- Freezer-bag fill stand ("bag-in-bin" holder) ----------
H          = 200.0          # rim height
T_WALL     = 3.0
T_FLOOR    = 4.0
W_BOT, D_BOT = 150.0, 90.0  # outer footprint (on the bed)
W_WT,  D_WT  = 160.0, 100.0 # outer wall at base of the rim flare
Z_FLARE0   = 186.0
Z_FLARE1   = 190.0
W_FL,  D_FL  = 166.0, 106.0 # outer at rim top (widest point)
R_OUT      = 12.0
R_IN       = 9.0
RIM        = 6.0            # rim face width

W_IN_BOT, D_IN_BOT = W_BOT - 2*T_WALL, D_BOT - 2*T_WALL   # 144 x 84
W_IN_TOP, D_IN_TOP = W_FL - 2*RIM,    D_FL - 2*RIM        # 154 x 94

def rr(w, d, z, r):
    """rounded rectangle wire on a plane at height z"""
    return (cq.Workplane("XY").workplane(offset=z)
            .rect(w, d).vertices().fillet(r))

# ---------- outer shell: footprint -> wall -> 45-ish flare -> rim band ------
outer = (cq.Workplane("XY")
         .rect(W_BOT, D_BOT).vertices().fillet(R_OUT)
         .workplane(offset=Z_FLARE0).rect(W_WT, D_WT).vertices().fillet(R_OUT)
         .workplane(offset=Z_FLARE1 - Z_FLARE0)
         .rect(W_FL, D_FL).vertices().fillet(R_OUT)
         .workplane(offset=H - Z_FLARE1).rect(W_FL, D_FL).vertices().fillet(R_OUT)
         .loft())

# ---------- inner cavity (open top, floor 4 mm) -----------------------------
cavity = (cq.Workplane("XY").workplane(offset=T_FLOOR)
          .rect(W_IN_BOT, D_IN_BOT).vertices().fillet(R_IN)
          .workplane(offset=H + 12.0 - T_FLOOR)
          .rect(W_IN_TOP, D_IN_TOP).vertices().fillet(R_IN)
          .loft())

body = outer.cut(cavity)

# ---------- bag-edge grip slots in the rim face (4 x, at mid-sides) --------
for sx, sy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
    cx = sx * (W_FL/2 - RIM/2)
    cy = sy * (D_FL/2 - RIM/2)
    if sx == 0:
        slot = cq.Workplane("XY").workplane(offset=H - 3.0).box(26, 2.4, 4)
    else:
        slot = cq.Workplane("XY").workplane(offset=H - 3.0).box(2.4, 26, 4)
    body = body.cut(slot.translate((cx, cy, 0)))

# ---------- soften the footprint edge --------------------------------------
body = body.edges("<Z").chamfer(1.2)

result = body
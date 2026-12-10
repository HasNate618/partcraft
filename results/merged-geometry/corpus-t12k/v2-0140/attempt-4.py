import cadquery as cq

# ---------- Freezer-bag fill stand ("bag-in-bin" holder) ----------
H          = 190.0          # rim height
T_WALL     = 2.6
T_FLOOR    = 3.2
W_BOT, D_BOT = 131.0, 78.0  # outer footprint (on the bed)
W_WT,  D_WT  = 141.0, 88.0  # outer wall at base of the rim flare
Z_FLARE0   = 176.0
Z_FLARE1   = 180.0
W_FL,  D_FL  = 147.0, 94.0  # outer at rim top (widest point -> holds the bag)
R_OUT      = 11.0
R_IN       = 8.0
RIM        = 6.0            # rim face width

W_IN_BOT, D_IN_BOT = W_BOT - 2*T_WALL, D_BOT - 2*T_WALL   # 125.8 x 72.8
W_IN_TOP, D_IN_TOP = W_FL - 2*RIM,    D_FL - 2*RIM        # 135 x 82

S2 = 0.7071067811865476

def rr_wire(w, d, r, z):
    """closed rounded-rectangle wire at height z"""
    W, D = w/2.0, d/2.0
    x, y = W - r, D - r
    c = r * S2
    return (cq.Workplane("XY").workplane(offset=z)
            .moveTo(-x, -D)
            .lineTo(x, -D)
            .threePointArc((x + c, -y - c), (W, -y))
            .lineTo(W, y)
            .threePointArc((x + c, y + c), (x, D))
            .lineTo(-x, D)
            .threePointArc((-x - c, y + c), (-W, y))
            .lineTo(-W, -y)
            .threePointArc((-x - c, -y - c), (-x, -D))
            .close()
            .wire().val())

# ---------- outer shell: footprint -> wall -> flare -> vertical rim band ----
outer = cq.Solid.makeLoft(
    [rr_wire(W_BOT, D_BOT, R_OUT, 0.0),
     rr_wire(W_WT,  D_WT,  R_OUT, Z_FLARE0),
     rr_wire(W_FL,  D_FL,  R_OUT, Z_FLARE1),
     rr_wire(W_FL,  D_FL,  R_OUT, H)],
    ruled=True)

# ---------- inner cavity: open top, 4 mm floor ------------------------------
cavity = cq.Solid.makeLoft(
    [rr_wire(W_IN_BOT, D_IN_BOT, R_IN, T_FLOOR),
     rr_wire(W_IN_TOP, D_IN_TOP, R_IN, H + 12.0)],
    ruled=True)

body = cq.Workplane("XY").add(outer).cut(cq.Workplane("XY").add(cavity))

# ---------- bag-edge grip slots in the rim face (one per side) --------------
for sx, sy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
    cx = sx * (W_FL/2.0 - RIM/2.0)
    cy = sy * (D_FL/2.0 - RIM/2.0)
    if sx == 0:
        slot = cq.Workplane("XY").workplane(offset=H - 3.0).box(26, 2.4, 4)
    else:
        slot = cq.Workplane("XY").workplane(offset=H - 3.0).box(2.4, 26, 4)
    body = body.cut(slot.translate((cx, cy, 0.0)))

# ---------- soften the footprint edge for a clean first layer --------------
body = body.edges("<Z").chamfer(1.2)

result = body
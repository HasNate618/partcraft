import cadquery as cq

# ---------- parameters (mm) ----------
H        = 90.0     # overall height
W        = 50.0     # overall width
PLATE_T  = 4.0      # rear wall thickness
BACK_D   = 11.5     # depth of rear slab (plate + web)
CY       = 32.0     # C-channel centre, in depth direction
R_OUT    = 24.0     # channel outer radius (4 mm wall around 40 mm bore)
R_IN     = 20.0     # channel bore radius  -> 40 mm bore for 35 mm bar
SLOT_H   = 25.0     # strap slot height
SLOT_Z   = H / 2.0  # slot vertically centred
SLOT_D   = 4.0      # strap slot thickness (through the web)

# ---------- rear slab: strap plate + web that feeds the C-channel ----------
base = (cq.Workplane("XY")
        .box(W, BACK_D, H)
        .translate((0, BACK_D / 2.0, H / 2.0))
        .edges("|Z")
        .chamfer(2.0))

# ---------- C-channel (40 mm bore, 4 mm wall, full 90 mm tall) ----------
ring = (cq.Workplane("XY")
        .center(0, CY)
        .circle(R_OUT)
        .circle(R_IN)
        .extrude(H))

# ---------- snap mouth: 30 mm throat flaring to 36 mm lead-in ----------
mouth = (cq.Workplane("XY")
         .polyline([(-16.0, 25.0), (16.0, 25.0), (19.0, 60.0), (-19.0, 60.0)])
         .close()
         .extrude(H + 2.0)
         .translate((0, 0, -1.0)))

# ---------- 25 mm strap slot, lateral tunnel at the back ----------
slot = (cq.Workplane("XY")
        .box(W + 4.0, SLOT_D, SLOT_H)
        .translate((0, PLATE_T + SLOT_D / 2.0, SLOT_Z)))

result = base.union(ring).cut(mouth).cut(slot)

# ---------- 1.5 mm lead-in chamfers on both bore ends (eases bar entry) ----------
top_ch = cq.Solid.makeCone(R_IN, R_IN + 1.6, 1.5, cq.Vector(0, CY, H - 1.5), cq.Vector(0, 0, 1))
bot_ch = cq.Solid.makeCone(R_IN + 1.6, R_IN, 1.5, cq.Vector(0, CY, 0.0), cq.Vector(0, 0, 1))
result = result.cut(top_ch).cut(bot_ch)
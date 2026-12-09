import cadquery as cq

# ---------------- parameters (mm) ----------------
R_FLANGE   = 45.0     # flange outer radius   -> 90 mm OD
R_GROOVE   = 39.0     # groove bottom radius  -> 78 mm dia at groove edges
CROWN      = 0.5      # crown rise at groove centre (keeps a flat belt centred)
W_TOTAL    = 44.0     # overall face width
GROOVE_W   = 28.0     # groove opening width at the rim (wide belt seat)
TAPER      = 1.0      # groove walls slope inward this much -> printable overhang
BORE_R     = 6.0      # 12 mm shaft bore
KEY_W      = 4.0      # keyway width
KEY_DEPTH  = 1.8      # keyway depth (ISO 773, 12 mm shaft)
N_HOLES    = 5        # lightening holes
HOLE_D     = 14.0
HOLE_PCD_R = 27.5

z0 = (W_TOTAL - GROOVE_W) / 2.0
z1 = W_TOTAL - z0
zc = W_TOTAL / 2.0

CH_RIM = 1.0          # chamfer on the flange rim edges
CH_BORE = 0.5         # lead-in chamfer on the bore

# ---------------- revolved blank ----------------
blank = (cq.Workplane("XZ")
         .moveTo(BORE_R, CH_BORE)
         .lineTo(BORE_R + CH_BORE, 0)
         .lineTo(R_FLANGE - CH_RIM, 0)
         .lineTo(R_FLANGE, CH_RIM)
         .lineTo(R_FLANGE, z0)
         .lineTo(R_GROOVE, z0 + TAPER)
         .threePointArc((R_GROOVE + CROWN, zc), (R_GROOVE, z1 - TAPER))
         .lineTo(R_FLANGE, z1)
         .lineTo(R_FLANGE, W_TOTAL - CH_RIM)
         .lineTo(R_FLANGE - CH_RIM, W_TOTAL)
         .lineTo(BORE_R + CH_BORE, W_TOTAL)
         .lineTo(BORE_R, W_TOTAL - CH_BORE)
         .close()
         .revolve(360, (0, 0), (0, 1)))

# ---------------- keyway ----------------
key = (cq.Workplane("XY")
       .box(3.6, KEY_W, W_TOTAL + 12)
       .translate((BORE_R + KEY_DEPTH / 2.0, 0, W_TOTAL / 2.0)))
pulley = blank.cut(key)

# ---------------- lightening holes ----------------
for i in range(N_HOLES):
    h = (cq.Workplane("XY")
         .center(HOLE_PCD_R, 0)
         .circle(HOLE_D / 2.0)
         .extrude(W_TOTAL + 12)
         .translate((0, 0, -6))
         .rotate((0, 0, 0), (0, 0, 1), i * 360.0 / N_HOLES))
    pulley = pulley.cut(h)

result = pulley
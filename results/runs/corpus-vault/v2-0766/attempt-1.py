import cadquery as cq

# ---------------- parameters (mm) ----------------
L      = 50.0              # clamp body length (X)
WALL   = 3.0               # wall thickness
GAP    = 20.0              # C-opening
W      = GAP + 2 * WALL    # 26  overall width  (Y)
H      = W                 # 26  overall height (Z)
CH     = 1.5               # lead-in chamfer at the jaw tips
FR     = 1.5               # fillet radius at the gap floor
RIB    = 4.0               # cable-channel block thickness (Y)
CHAN_W = 6.0               # cable channel width  (Z)
LIP    = 0.5               # snap-lip height (Z)
LIP_T  = 2.0               # snap-lip depth from outer face (Y)
SLOT_W = 10.0              # strap slot width  (X)
SLOT_L = 10.0              # strap slot length (Y)

y_in  = WALL               # 3   inner face of -Y jaw
y_in2 = WALL + GAP         # 23  inner face of +Y jaw
y_out = W                  # 26  outer face of +Y jaw
e     = FR * 0.7071

# ---------------- C-section profile in the YZ plane ----------------
prof = (cq.Workplane("YZ")
        .moveTo(0, 0)
        .lineTo(W, 0)
        .lineTo(W, H)
        .lineTo(y_out - CH, H)                      # +Y jaw tip
        .lineTo(y_in2, H - CH)                      # lead-in chamfer
        .lineTo(y_in2, y_in + FR)
        .threePointArc((y_in2 - FR + e, y_in + FR - e), (y_in2 - FR, y_in))
        .lineTo(y_in + FR, y_in)
        .threePointArc((y_in + FR - e, y_in + FR - e), (y_in, y_in + FR))
        .lineTo(y_in, H - CH)
        .lineTo(CH, H)                              # -Y jaw tip
        .lineTo(0, H)
        .close())
body = prof.extrude(L / 2, both=True)

# ---------------- cable channel block on the +Y side ----------------
block = (cq.Workplane("XY")
         .box(L, RIB + 1.0, H, centered=(True, False, False))
         .translate((0, y_out - 1.0, 0)))           # y 25..30, z 0..26

part = body.union(block)

# channel groove: 6 wide x 4 deep, floor = original jaw face
z_c = 13.0
groove = (cq.Workplane("XY")
          .box(L + 2, 5.0, CHAN_W, centered=(True, True, True))
          .translate((0, y_out + 2.5, z_c)))        # y 26..31, z 10..16
part = part.cut(groove)

# snap-lip mouth: 5 mm opening over the outer 2 mm
mouth = (cq.Workplane("XY")
         .box(L + 2, 2.0 * LIP_T, CHAN_W - 2.0 * LIP, centered=(True, True, True))
         .translate((0, y_out + RIB, z_c)))         # y 28..32, z 10.5..15.5
part = part.cut(mouth)

# ---------------- 10 mm strap slot through the web ----------------
slot = (cq.Workplane("XY")
        .box(SLOT_W, SLOT_L, 10.0, centered=(True, True, True))
        .translate((0, W / 2, WALL / 2)))           # y 8..18, through z 0..3
part = part.cut(slot)

result = part.clean()
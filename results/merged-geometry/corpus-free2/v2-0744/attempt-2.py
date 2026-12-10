import cadquery as cq

# ---------------- parameters (mm) ----------------
FLANGE_R    = 125.0      # 250 mm flange diameter
FLANGE_T    = 3.0        # flange wall thickness
CORE_R      = 90.0       # 180 mm core diameter
WALL        = 3.0        # core wall thickness
CORE_IR     = CORE_R - WALL
SPAN        = 120.0      # clear distance between the two flanges
Z_TOP       = FLANGE_T + SPAN          # 123 : underside of upper flange
HZ          = Z_TOP + FLANGE_T         # 126 : top face of upper flange

FLAT_Y      = 104.0      # two rim flats so the part fits the 250 x 210 bed

SLOT_W      = 20.0       # hose entry slot width
NOTCH_W     = 8.0        # hose notch width
NOTCH_DEPTH = 12.0       # notch depth into flange rim

HANDLE_LEN  = 40.0       # crank handle grip length
HANDLE_D    = 16.0
HANDLE_POS  = 100.0      # crank handle radius from axis

# ---------------- lower flange + hollow core + upper flange ----------------
bottom = cq.Workplane("XY").circle(FLANGE_R).extrude(FLANGE_T)

core = (cq.Workplane("XY")
        .workplane(offset=FLANGE_T)
        .circle(CORE_R)
        .circle(CORE_IR)
        .extrude(SPAN))

top = (cq.Workplane("XY")
       .workplane(offset=Z_TOP)
       .circle(FLANGE_R)
       .extrude(FLANGE_T))

body = bottom.union(core).union(top)

# ---------------- 20 mm wide hose entry slot through the core walls ----------------
slot = (cq.Workplane("XY")
        .workplane(offset=FLANGE_T)
        .rect(2 * CORE_R + 10.0, SLOT_W)
        .extrude(SPAN))
body = body.cut(slot)

# ---------------- 8 mm hose notch in the rim of both flanges ----------------
notch = (cq.Workplane("XY")
         .workplane(offset=-1.0)
         .center(-(FLANGE_R - NOTCH_DEPTH / 2.0), 0.0)
         .rect(NOTCH_DEPTH + 1.0, NOTCH_W)
         .extrude(HZ + 2.0))
body = body.cut(notch)

# ---------------- 40 mm crank handle on the upper flange ----------------
boss = (cq.Workplane("XY")
        .workplane(offset=HZ)
        .center(HANDLE_POS, 0.0)
        .circle(HANDLE_D / 2.0 + 4.0)
        .extrude(2.0))

grip = (cq.Workplane("XY")
        .workplane(offset=HZ + 2.0)
        .center(HANDLE_POS, 0.0)
        .circle(HANDLE_D / 2.0)
        .extrude(HANDLE_LEN))
grip = grip.faces(">Z").edges().fillet(4.0)

body = body.union(boss).union(grip)

# ---------------- two rim flats so the 250 mm flange fits the printer bed ----------------
flats = (cq.Workplane("XY")
         .workplane(offset=-1.0)
         .rect(400.0, 2 * (FLANGE_R - FLAT_Y))
         .extrude(HZ + 5.0))
body = body.cut(flats.translate((0.0, FLAT_Y + (FLANGE_R - FLAT_Y), 0.0)))
body = body.cut(flats.translate((0.0, -(FLAT_Y + (FLANGE_R - FLAT_Y)), 0.0)))

result = body
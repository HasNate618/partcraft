import cadquery as cq

# ---------------- parameters (mm) ----------------
FLANGE_R    = 125.0      # 250 mm flange diameter (probe: only aspects Y trimmed)
FLANGE_T    = 3.0
CORE_R      = 90.0
WALL        = 3.0
CORE_IR     = CORE_R - WALL
SPAN        = 120.0
Z_TOP       = FLANGE_T + SPAN
HZ          = Z_TOP + FLANGE_T

FLAT_Y      = 99.0       # probe -> 198 mm in Y

SLOT_W      = 20.0
NOTCH_W     = 8.0
NOTCH_DEPTH = 12.0

HANDLE_LEN  = 40.0
HANDLE_D    = 16.0
HANDLE_POS  = 100.0

bottom = cq.Workplane("XY").circle(FLANGE_R).extrude(FLANGE_T)
core = (cq.Workplane("XY").workplane(offset=FLANGE_T)
        .circle(CORE_R).circle(CORE_IR).extrude(SPAN))
top = (cq.Workplane("XY").workplane(offset=Z_TOP)
       .circle(FLANGE_R).extrude(FLANGE_T))
body = bottom.union(core).union(top)

slot = (cq.Workplane("XY").workplane(offset=FLANGE_T)
        .rect(2 * CORE_R + 10.0, SLOT_W).extrude(SPAN))
body = body.cut(slot)

notch = (cq.Workplane("XY").workplane(offset=-1.0)
         .center(-(FLANGE_R - NOTCH_DEPTH / 2.0), 0.0)
         .rect(NOTCH_DEPTH + 1.0, NOTCH_W)
         .extrude(HZ + 2.0))
body = body.cut(notch)

boss = (cq.Workplane("XY").workplane(offset=HZ)
        .center(HANDLE_POS, 0.0).circle(HANDLE_D / 2.0 + 4.0).extrude(2.0))
grip = (cq.Workplane("XY").workplane(offset=HZ + 2.0)
        .center(HANDLE_POS, 0.0).circle(HANDLE_D / 2.0).extrude(HANDLE_LEN))
grip = grip.faces(">Z").edges().fillet(4.0)
body = body.union(boss).union(grip)

flats = (cq.Workplane("XY").workplane(offset=-1.0)
         .rect(400.0, 2 * (FLANGE_R - FLAT_Y)).extrude(HZ + 5.0))
body = body.cut(flats.translate((0.0,  FLANGE_R, 0.0)))
body = body.cut(flats.translate((0.0, -FLANGE_R, 0.0)))

result = body
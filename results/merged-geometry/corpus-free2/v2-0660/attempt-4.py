import cadquery as cq

# ---- parameters (mm) ----------------------------------------------------
L, W, H = 300.0, 120.0, 90.0    # outer length, width, height
WALL = 3.0                      # side wall thickness
BASE = 4.0                      # floor thickness
SLOT_W = 15.0                   # cable slot width (on the short sides)
SLOT_DEPTH = 20.0               # cable slot depth down from the rim
RIB_T = 5.0                     # standoff rib thickness
RIB_H = 20.0                    # standoff rib height above the floor top

# ---- hollow open-top box -------------------------------------------------
outer = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))

inner = (cq.Workplane("XY")
         .workplane(offset=BASE)
         .box(L - 2 * WALL, W - 2 * WALL, H - BASE + 1.0, centered=(True, True, False)))

box = outer.cut(inner)

# ---- two internal standoff ribs (full internal width) --------------------
# they sit on the floor so cable runs can pass beneath the power strip
RIB_LEN = W - 2 * WALL + 1.0     # slightly proud so each rib fuses to both walls
for x in (-L / 4.0, L / 4.0):
    rib = (cq.Workplane("XY")
           .workplane(offset=BASE - 0.5)
           .center(x, 0)
           .box(RIB_T, RIB_LEN, RIB_H + 0.5, centered=(True, True, False)))
    box = box.union(rib)

# ---- 15 mm cable slots on both short sides (open at the top rim) ---------
for sx in (1, -1):
    cx = sx * (L / 2.0 - WALL / 2.0)
    notch = (cq.Workplane("XY")
             .workplane(offset=H - SLOT_DEPTH)
             .center(cx, 0)
             .box(2 * WALL + 4.0, SLOT_W, SLOT_DEPTH + 2.0, centered=(True, True, False)))
    round_bottom = (cq.Workplane("YZ")
                    .center(0, H - SLOT_DEPTH)
                    .circle(SLOT_W / 2.0)
                    .extrude(2 * WALL + 4.0, both=True)
                    .translate((cx, 0, 0)))
    box = box.cut(notch).cut(round_bottom)

result = box
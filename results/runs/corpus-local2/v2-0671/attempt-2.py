import cadquery as cq

# Spice packet organizer: open-front, open-top comb rack
L, W, H = 300.0, 80.0, 100.0      # overall envelope
BASE = 3.0                         # base thickness
WALL = 3.0                         # back wall thickness
DIV  = 2.0                         # divider thickness
SLOT_W = 40.0                      # clear slot width
N = 6                              # number of slots
SLOT_D = W - WALL                  # 77 mm deep slots (spec ~80 mm)
SLOT_H = H - BASE                  # 97 mm tall open-top slots

# Surplus length (300 - 6*40 - 5*2 = 50) absorbed as reinforced end panels
END = (L - (N * SLOT_W + (N - 1) * DIV)) / 2.0   # = 25.0 mm

body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))

# Slot pockets: open at the top and at the front (-Y), closed by back wall (+Y)
cutters = None
x0 = -L / 2.0 + END
y_center = (-W / 2.0 + (W / 2.0 - WALL)) / 2.0   # center of 77 mm deep cavity
for i in range(N):
    xs = x0 + i * (SLOT_W + DIV)
    pocket = (
        cq.Workplane("XY")
        .box(SLOT_W, SLOT_D, SLOT_H, centered=(True, True, True))
        .translate((xs + SLOT_W / 2.0, y_center, BASE + SLOT_H / 2.0))
    )
    cutters = pocket if cutters is None else cutters.union(pocket)

rack = body.cut(cutters)

# soften the top rim / fin tops so packet edges and fingers aren't cut
result = rack.faces(">Z").edges().chamfer(0.8)
import cadquery as cq

L = 150.0      # length  (X)
W = 80.0       # depth   (Y)
H = 70.0       # height  (Z)
BASE = 5.0     # base thickness
WALL = 1.5     # wall thickness
LIP_H = 20.0   # front lip height
SLOT_W = 12.0  # slot width
PITCH = 14.0   # slot pitch
DIV_T = PITCH - SLOT_W          # 2.0 mm divider between slots
N_SLOTS = 5

# end ribs absorb the leftover width so the 5 slots land on an exact 14 mm pitch
end_rib = (W - 2 * WALL - N_SLOTS * SLOT_W - (N_SLOTS - 1) * DIV_T) / 2.0   # 4.5

# solid outer block
result = cq.Workplane("XY").box(L, W, H, centered=(False, False, False))

# five open-top slots, running the full 150 mm length
y = WALL + end_rib
for i in range(N_SLOTS):
    cutter = (cq.Workplane("XY")
              .box(L - 2 * WALL, SLOT_W, H + 1 - BASE, centered=(False, False, False))
              .translate((WALL, y, BASE)))
    result = result.cut(cutter)
    y += SLOT_W + DIV_T

# relieve everything above the 20 mm front lip
lip_cut = (cq.Workplane("XY")
           .box(L - 2 * WALL, WALL, H + 1 - LIP_H, centered=(False, False, False))
           .translate((WALL, 0.0, LIP_H)))
result = result.cut(lip_cut)

result = result.clean()
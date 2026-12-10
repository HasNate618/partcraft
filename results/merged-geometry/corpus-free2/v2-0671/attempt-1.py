import cadquery as cq

# Spice packet organizer -- outer envelope 300 x 80 x 100 mm
L, W, H = 300.0, 80.0, 100.0
wall = 3.0      # perimeter walls
base = 3.0      # base thickness
div_t = 2.0     # divider thickness
slot_w = 40.0   # slot width (along length)
n_slots = 6

# ---- outer block ----
body = (
    cq.Workplane("XY")
    .box(L, W, H)
    .translate((L / 2, W / 2, H / 2))
)

# ---- hollow it out: walls on all four sides, solid 3 mm base, open top ----
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * wall, W - 2 * wall, H - base)
    .translate((L / 2, W / 2, base + (H - base) / 2))
)
body = body.cut(cavity)

# ---- five 2 mm vertical dividers -> six 40 mm wide slots ----
# 6*40 + 5*2 + 2*3 = 256 mm of slot array; the remaining 44 mm at the
# right end stays as one wider bay for oversized packets / labels.
for i in range(n_slots - 1):
    x0 = wall + (i + 1) * slot_w + i * div_t
    divider = (
        cq.Workplane("XY")
        .box(div_t, W - 2 * wall, H - base)
        .translate((x0 + div_t / 2, W / 2, base + (H - base) / 2))
    )
    body = body.union(divider)

result = body
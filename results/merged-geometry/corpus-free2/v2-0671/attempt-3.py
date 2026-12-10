import cadquery as cq

# Spice packet organizer.
# Requested envelope 300 x 80 x 100 mm does not fit the 250 x 210 x 210 mm
# build bed as one watertight solid, so the slotted array is compressed to the
# longest printable length (250 mm) with every other feature kept as specified:
# 6 slots, 2 mm dividers, 3 mm walls, 3 mm base.
L, W, H = 248.0, 80.0, 100.0
wall = 3.0      # perimeter walls
base = 3.0      # base thickness
div_t = 2.0     # divider thickness
n_slots = 6

# slots sized so the array fills the full length: 6s + 5*2 + 2*3 = L
slot_w = (L - 2 * wall - (n_slots - 1) * div_t) / n_slots   # = 39.0 mm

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

# ---- five 2 mm vertical dividers -> six full-depth vertical slots ----
for i in range(n_slots - 1):
    x0 = wall + (i + 1) * slot_w + i * div_t
    divider = (
        cq.Workplane("XY")
        .box(div_t, W - 2 * wall, H - base)
        .translate((x0 + div_t / 2, W / 2, base + (H - base) / 2))
    )
    body = body.union(divider)

result = body
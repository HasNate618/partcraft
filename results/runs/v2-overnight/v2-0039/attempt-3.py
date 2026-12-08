import cadquery as cq

# Cutlery divider tray for a kitchen drawer, sized to print on a
# 250 x 210 mm bed. Outer 240 x 200 x 25 mm, walls/floor 2.4 mm.
# Four lengthwise lanes: forks (55), knives (45), spoons (55),
# plus a small-utensil lane split into two compartments by a cross divider.

L, W, H = 240.0, 200.0, 25.0
t = 2.4    # wall / divider thickness
fl = 2.4   # floor thickness

Li = L - 2 * t   # interior length
Wi = W - 2 * t   # interior width

lane_w = [55.0, 45.0, 55.0]
small_w = Wi - sum(lane_w) - 3 * t   # remaining width for small lane

# --- outer shell with cavity ---
tray = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
tray = tray.edges("|Z").fillet(3.0)   # rounded corners, drawer-friendly
cavity = (
    cq.Workplane("XY")
    .box(Li, Wi, H, centered=(True, True, False))
    .translate((0, 0, fl))
)
tray = tray.cut(cavity)

# --- lengthwise dividers between lanes ---
y = -Wi / 2.0
divider_ys = []
for w in lane_w:
    y += w
    divider_ys.append(y + t / 2.0)
    y += t

for yc in divider_ys:
    div = (
        cq.Workplane("XY")
        .box(t, Wi, H - fl, centered=(True, True, False))
        .translate((0, yc, fl))
    )
    tray = tray.union(div)

# --- cross divider splitting the small lane into two compartments ---
y_small_start = divider_ys[-1] + t / 2.0
cross = (
    cq.Workplane("XY")
    .box(t, small_w, H - fl, centered=(True, True, False))
    .translate((0, y_small_start + small_w / 2.0, fl))
)
tray = tray.union(cross)

# --- light chamfer on the top outer rim only ---
tray = tray.edges(">Z and (not %LINE and (|X or |Y))").chamfer(0.6)

result = tray
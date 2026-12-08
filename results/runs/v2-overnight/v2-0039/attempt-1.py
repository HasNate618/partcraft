import cadquery as cq

# Cutlery divider tray for a standard kitchen drawer.
# Outer size 340 x 240 x 30 mm (slides into a ~460 mm wide drawer),
# wall and floor thickness 2.5 mm.
# Four lengthwise lanes: forks (68), knives (56), spoons (68),
# and a narrower lane split into two small compartments for
# teaspoons / small utensils.

L, W, H = 340.0, 240.0, 30.0   # outer length, width, height
t = 2.5                        # wall / divider thickness
fl = 2.5                       # floor thickness

Li = L - 2 * t                 # interior length 335
Wi = W - 2 * t                 # interior width 235

# Lane widths along Y (from -Y to +Y): forks, knives, spoons, small utensils
lane_w = [68.0, 56.0, 68.0]
small_w = Wi - sum(lane_w) - 3 * t   # remaining width for the small lane

# --- outer shell with cavity ---
tray = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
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
    divider_ys.append(y + t / 2.0)   # centre of divider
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

# --- light chamfer on top outer edges for a finished look ---
tray = tray.edges(">Z").chamfer(0.8)

result = tray
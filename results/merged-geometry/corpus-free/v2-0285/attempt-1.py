import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 350.0, 250.0, 45.0      # outer footprint and overall height
WALL, FLOOR = 2.0, 3.0            # wall thickness, floor thickness
RC = 6.0                          # outer plan corner radius
RI = RC - WALL                    # inner plan corner radius
DIV = 2.0                         # divider thickness
RUNS = 3                          # lengthwise runs

inner_l = L - 2 * WALL            # 346
inner_w = W - 2 * WALL            # 246
run_w = (inner_w - (RUNS - 1) * DIV) / RUNS   # 80.667 clear width per run

# ---------------- outer shell ----------------
outer = (cq.Workplane("XY")
         .rect(L, W).extrude(H)
         .edges("|Z").fillet(RC))

cavity = (cq.Workplane("XY").workplane(offset=FLOOR)
          .rect(inner_l, inner_w).extrude(H - FLOOR)
          .edges("|Z").fillet(RI))

tray = outer.cut(cavity)

# ---------------- lengthwise dividers (2 mm) ----------------
div_l = inner_l + 2.0             # 1 mm bite into each end wall for a solid fuse
div_h = H - FLOOR + 1.0           # 1 mm bite into the floor, flush at the rim

y = -inner_w / 2 + run_w + DIV / 2
dividers = None
for _ in range(RUNS - 1):
    b = (cq.Workplane("XY").workplane(offset=FLOOR - 1.0)
         .center(0, y).rect(div_l, DIV).extrude(div_h))
    dividers = b if dividers is None else dividers.union(b)
    y += run_w + DIV

result = tray.union(dividers)
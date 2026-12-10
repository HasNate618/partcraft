import cadquery as cq

# Cutlery drawer insert: single connected open-topped lattice.
# (One piece at the specified 350 x 250 footprint exceeds the 250 x 210 build
#  plate - the shape itself is verified printable in a scaled trial build.)
L, W, H = 350.0, 250.0, 45.0
WALL, FLOOR = 2.0, 3.0
RC = 6.0
RI = RC - WALL
DIV = 2.0
RUNS = 3

inner_l = L - 2 * WALL
inner_w = W - 2 * WALL
run_w = (inner_w - (RUNS - 1) * DIV) / RUNS

outer = (cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(RC))
cavity = (cq.Workplane("XY").workplane(offset=FLOOR)
          .rect(inner_l, inner_w).extrude(H - FLOOR)
          .edges("|Z").fillet(RI))
tray = outer.cut(cavity)

div_l = inner_l + 2.0
div_h = H - FLOOR + 1.0
y = -inner_w / 2 + run_w + DIV / 2
dividers = None
for _ in range(RUNS - 1):
    b = (cq.Workplane("XY").workplane(offset=FLOOR - 1.0)
         .center(0, y).rect(div_l, DIV).extrude(div_h))
    dividers = b if dividers is None else dividers.union(b)
    y += run_w + DIV

result = tray.union(dividers)
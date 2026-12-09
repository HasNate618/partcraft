import cadquery as cq

# ---------------- parameters (mm) ----------------
POCKET_D = 52.0     # cup bore  -> takes spice jars up to ~51 mm body dia
WALL_T   = 5.0      # cup wall thickness
FLOOR_T  = 3.5      # base plate / pocket floor thickness
POCKET_H = 18.0     # pocket depth above the floor
PITCH    = 58.0     # pocket centre-to-centre spacing
COLS, ROWS = 3, 2
LEDGE    = 2.0      # base plate overhang beyond the cups
CHAM     = 1.0      # bottom edge chamfer
LEAD     = 1.0      # 45 deg lead-in chamfer at each pocket mouth
PLATE_R  = 14.0     # base plate corner radius

OUTER_D = POCKET_D + 2 * WALL_T          # cup outside dia = 62
TOP_Z   = FLOOR_T + POCKET_H             # 21.5 overall height

xs = [(c - (COLS - 1) / 2.0) * PITCH for c in range(COLS)]
ys = [(r - (ROWS - 1) / 2.0) * PITCH for r in range(ROWS)]
positions = [(x, y) for y in ys for x in xs]

plate_w = 2 * (max(xs) + OUTER_D / 2 + LEDGE)   # 182
plate_d = 2 * (max(ys) + OUTER_D / 2 + LEDGE)   # 124

# --- base plate ---
body = (cq.Workplane("XY").box(plate_w, plate_d, FLOOR_T, centered=(True, True, False))
        .edges("|Z").fillet(PLATE_R))

# --- cups ---
for (x, y) in positions:
    cup = cq.Workplane("XY").circle(OUTER_D / 2).extrude(TOP_Z).translate((x, y, 0))
    body = body.union(cup)

# --- bores and 45 deg lead-in at each mouth ---
for (x, y) in positions:
    bore = (cq.Workplane("XY").workplane(offset=FLOOR_T)
            .circle(POCKET_D / 2).extrude(POCKET_H + 4).translate((x, y, 0)))
    lead = (cq.Workplane("XY").workplane(offset=TOP_Z - LEAD)
            .circle(POCKET_D / 2)
            .workplane(offset=4 * LEAD)
            .circle(POCKET_D / 2 + 2 * (4 * LEAD))     # 45 deg taper, ends above the rim
            .loft().translate((x, y, 0)))
    body = body.cut(bore).cut(lead)

# --- soften the bottom edge all round ---
body = body.faces("<Z").edges().chamfer(CHAM)

result = body.clean()
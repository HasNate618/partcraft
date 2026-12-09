import cadquery as cq

# ---------------- parameters (mm) ----------------
POCKET_D = 52.0     # cup bore (takes spice jars up to ~51 mm dia)
WALL_T   = 5.0      # cup wall thickness
FLOOR_T  = 4.0      # base / pocket floor thickness
POCKET_H = 20.0     # cup depth above the floor
PITCH    = 56.0     # pocket centre spacing (4 mm web between neighbouring cups)
COLS     = 3
ROWS     = 2
CHAM     = 1.0

OUTER_D = POCKET_D + 2 * WALL_T
TOTAL_H = FLOOR_T + POCKET_H

positions = [((c - (COLS - 1) / 2.0) * PITCH, (r - (ROWS - 1) / 2.0) * PITCH)
             for r in range(ROWS) for c in range(COLS)]

# honeycomb body: union of overlapping cups
body = None
for (x, y) in positions:
    cup = cq.Workplane("XY").circle(OUTER_D / 2).extrude(TOTAL_H).translate((x, y, 0))
    body = cup if body is None else body.union(cup)

# bore out the pockets
for (x, y) in positions:
    bore = (cq.Workplane("XY")
            .workplane(offset=FLOOR_T)
            .circle(POCKET_D / 2)
            .extrude(POCKET_H + 5)
            .translate((x, y, 0)))
    body = body.cut(bore)

# soften the outside bottom edge for bed adhesion
body = body.edges(cq.selectors.NearestToPointSelector((0, 0, 0))).chamfer(CHAM)

result = body.clean()

print("bbox:", result.val().BoundingBox())
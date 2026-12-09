import cadquery as cq

# ---------- Nespresso-Original style pod rack: 3 tiers x 5 pockets ----------
COLS, ROWS = 5, 3
PITCH        = 42.0   # pocket centre-to-centre spacing
POD_D        = 36.0   # pocket diameter (pods ~37 mm flange / ~30 mm base)
POCKET_DEPTH = 12.0   # how deep a pod sits in its pocket
BASE_T       = 16.0   # front deck height -> 4 mm floor under the pockets
RISE         = 30.0   # height gained per tier (pod is 30 mm tall)
WALL         = 4.0    # rim around the outermost pockets
FILLET       = 2.0    # outer corner radius
CHAMFER      = 1.5    # pocket lead-in chamfer
DRAIN_D      = 5.0    # drain / push-out hole in each pocket floor
FOOT_D       = 12.0
FOOT_DEPTH   = 2.0

W = (COLS - 1) * PITCH + POD_D + 2 * WALL     # overall width  (X)
D = (ROWS - 1) * PITCH + POD_D + 2 * WALL     # overall depth  (Y)
H = BASE_T + (ROWS - 1) * RISE                # overall height (Z)

XS   = [WALL + POD_D / 2 + j * PITCH for j in range(COLS)]
YS   = [WALL + POD_D / 2 + i * PITCH for i in range(ROWS)]
DECK = [BASE_T + i * RISE for i in range(ROWS)]
STEP_Y = [(YS[i] + YS[i + 1]) / 2 for i in range(ROWS - 1)]

part = cq.Workplane("XY").box(W, D, H, centered=False)

# ---- staircase: shave each tier down to its deck height ----
for i, ysplit in enumerate(STEP_Y):
    part = part.cut(
        cq.Workplane("XY", origin=(-1, 0, DECK[i]))
        .box(W + 2, ysplit + 1, H + 2, centered=False)
    )

# ---- soften the outer vertical corners ----
part = part.edges("|Z").fillet(FILLET)

# ---- pods pockets + lead-in chamfer + drain hole ----
for i in range(ROWS):
    z_deck = DECK[i]
    for j in range(COLS):
        x, y = XS[j], YS[i]

        pocket = (
            cq.Workplane("XY", origin=(x, y, z_deck - POCKET_DEPTH))
            .circle(POD_D / 2)
            .extrude(POCKET_DEPTH + 1)
        )
        part = part.cut(pocket)

        lead = cq.Workplane(obj=cq.Solid.makeCone(
            POD_D / 2, POD_D / 2 + CHAMFER, CHAMFER,
            cq.Vector(x, y, z_deck), cq.Vector(0, 0, 1)))
        part = part.cut(lead)

        drain = cq.Workplane(obj=cq.Solid.makeCylinder(
            DRAIN_D / 2, z_deck - POCKET_DEPTH + 2,
            cq.Vector(x, y, -1), cq.Vector(0, 0, 1)))
        part = part.cut(drain)

# ---- recesses for stick-on rubber feet ----
for fx, fy in [(16, 16), (W - 16, 16), (16, D - 16), (W - 16, D - 16)]:
    part = part.cut(
        cq.Workplane("XY", origin=(fx, fy, -0.5))
        .circle(FOOT_D / 2)
        .extrude(FOOT_DEPTH + 0.5)
    )

result = part
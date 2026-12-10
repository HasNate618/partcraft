import cadquery as cq

# ---------------------------------------------------------------- dimensions
W, D          = 120.0, 80.0     # footprint of the drip tray
BASE_H        = 8.0             # tray floor thickness
TRAY_H        = 4.0             # rim height above the floor
RIM_T         = 6.0             # rim wall thickness

INNER_X = W / 2 - RIM_T         # 54
INNER_Y = D / 2 - RIM_T         # 34

WALL_T  = 8.0                   # side wall thickness
CEN_T   = 6.0                   # centre support wall thickness
WALL_CX = INNER_X - WALL_T / 2  # 50

TOP_Z0, TOP_Z1 = 82.0, 94.0     # upper guide deck (thick, holds brushes)
MID_Z0, MID_Z1 = 44.0, 50.0     # lower guide deck

# ---------------------------------------------------------------- base tray
part = cq.Workplane("XY").box(W, D, BASE_H + TRAY_H, centered=(True, True, False))
part = part.cut(
    cq.Workplane("XY").workplane(offset=BASE_H)
    .rect(W - 2 * RIM_T, D - 2 * RIM_T)
    .extrude(TRAY_H + 1)
)

# ---------------------------------------------------------------- vertical supports
for cx, wt in ((-WALL_CX, WALL_T), (0.0, CEN_T), (WALL_CX, WALL_T)):
    part = part.union(
        cq.Workplane("XY").workplane(offset=BASE_H)
        .center(cx, 0)
        .rect(wt, 2 * INNER_Y)
        .extrude(TOP_Z1 - BASE_H)
    )

# ---------------------------------------------------------------- guide decks
for z0, z1 in ((MID_Z0, MID_Z1), (TOP_Z0, TOP_Z1)):
    part = part.union(
        cq.Workplane("XY").workplane(offset=z0)
        .rect(2 * INNER_X, 2 * INNER_Y)
        .extrude(z1 - z0)
    )

# ---------------------------------------------------------------- brush holes
holes = {
    12.0: [(-36, 21), (-12, 21), (12, 21), (36, 21)],          # wide wash brushes
    9.0:  [(-36, 7), (-24, 7), (-12, 7), (12, 7), (24, 7), (36, 7)],
    6.0:  [(-36, -7), (-24, -7), (-12, -7), (12, -7), (24, -7), (36, -7)],
    4.0:  [(-36, -21), (-24, -21), (-12, -21), (12, -21), (24, -21), (36, -21)],
}
for d, pts in holes.items():
    part = part.cut(
        cq.Workplane("XY").workplane(offset=MID_Z0 - 1)
        .pushPoints(pts).circle(d / 2).extrude(TOP_Z1 - MID_Z0 + 2)
    )
    # lead-in countersink on the top face of each deck
    for (px, py) in pts:
        for (deck_top, depth) in ((TOP_Z1, 2.0), (MID_Z1, 2.0)):
            part = part.cut(
                cq.Solid.makeCone(d / 2, d / 2 + 1.0, depth,
                                  cq.Vector(px, py, deck_top - depth),
                                  cq.Vector(0, 0, 1))
            )

result = part
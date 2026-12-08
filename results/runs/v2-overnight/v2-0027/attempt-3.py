import cadquery as cq
import math

# ------------------------------------------------------------------
# Chunky pair of bookends for heavy art books.
# All dimensions in millimetres.
#   base plate 110 deep x 120 wide x 16 thick  (slides under the books)
#   back wall  22 thick x 160 tall, tapered for a monolithic look
#   16 mm cove fillet where wall meets base = strength + heavy look
#   grip = 10 raised half-round ribs on the book face + 10 cut grooves
#          in the underside (no screws, no drilling into the shelf)
#   the two bookends are printed as ONE piece, joined by a thin
#   break-away tab in the middle that snaps off with side cutters
# ------------------------------------------------------------------

BASE_D   = 110.0   # base depth (how far it reaches under the books)
BASE_W   = 120.0   # base width along the shelf
BASE_T   = 16.0    # base thickness
WALL_T   = 22.0    # back wall thickness
WALL_H   = 160.0   # back wall height
FILLET_R = 16.0    # cove radius at the wall/base junction
TAPER    = 16.0    # how much narrower the wall top is than its foot

RIDGE_R    = 1.8   # grip rib radius (protrudes this much)
RIDGE_LEN  = 108.0 # grip rib length along the shelf
RIDGE_Z0   = 42.0
RIDGE_Z1   = 150.0
RIDGE_N    = 10

GROOVE_W = 3.5     # underside grip groove width
GROOVE_D = 1.2     # underside grip groove depth
GROOVE_N = 9

GAP   = 20.0       # clear space between the two base plates
MIRROR_X = 2 * BASE_D + GAP  # 240 -> bookend B sits at x = 130..240
MID_X    = MIRROR_X / 2.0    # 120 -> centre of the break-away tab

half = BASE_W / 2.0


def bookend():
    """One bookend: wall at x = 0..WALL_T, base reaching out to x = BASE_D."""
    # ---- side profile (XZ) extruded across the width -------------------
    fx = WALL_T + FILLET_R                 # 38
    fz = BASE_T + FILLET_R                 # 32
    mid = (fx - FILLET_R * 0.70710678, fz - FILLET_R * 0.70710678)

    body = (
        cq.Workplane("XZ")
        .moveTo(0, 0)
        .lineTo(BASE_D, 0)
        .lineTo(BASE_D, BASE_T)
        .lineTo(fx, BASE_T)
        .threePointArc(mid, (WALL_T, fz))
        .lineTo(WALL_T, WALL_H)
        .lineTo(0, WALL_H)
        .close()
        .extrude(half, both=True)
    )

    # ---- taper the wall sides so it reads as a solid carved monolith ---
    for s in (1, -1):
        cutter = (
            cq.Workplane("YZ")
            .moveTo(s * half, BASE_T - 1.0)
            .lineTo(s * half, WALL_H + 5.0)
            .lineTo(s * (half - TAPER), WALL_H + 5.0)
            .close()
            .extrude(WALL_T + 25.0)
        )
        body = body.cut(cutter)

    # ---- bevel the top of the wall -------------------------------------
    try:
        body = body.edges(
            cq.selectors.BoxSelector((-1, -half - 1, WALL_H - 2),
                                     (WALL_T + 1, half + 1, WALL_H + 2))
        ).chamfer(4.0)
    except Exception:
        pass

    # ---- bevel the outboard front of the base plate --------------------
    try:
        body = body.edges(
            cq.selectors.BoxSelector((BASE_D - 4, -half - 1, -1),
                                     (BASE_D + 1, half + 1, BASE_T + 1))
        ).chamfer(4.0)
    except Exception:
        pass

    # ---- grip grooves cut into the underside ---------------------------
    step = (BASE_D - 14.0) / (GROOVE_N - 1)
    for i in range(GROOVE_N):
        x = 7.0 + i * step
        g = (
            cq.Workplane("XY")
            .box(GROOVE_W, BASE_W + 4, GROOVE_D + 0.2, centered=(True, True, False))
            .translate((x, 0, -0.2))
        )
        body = body.cut(g)

    # ---- raised half-round grip ribs on the book-facing wall ----------
    rstep = (RIDGE_Z1 - RIDGE_Z0) / (RIDGE_N - 1)
    for i in range(RIDGE_N):
        z = RIDGE_Z0 + i * rstep
        rib = (
            cq.Workplane("XZ")
            .center(WALL_T, z)
            .circle(RIDGE_R)
            .extrude(RIDGE_LEN / 2.0, both=True)
        )
        body = body.union(rib)

    return body


a = bookend()
b = bookend().rotate((0, 0, 0), (0, 0, 1), 180).translate((MIRROR_X, 0, 0))

# ---- break-away tab that holds the pair together for printing ---------
tab = (
    cq.Workplane("XY")
    .box(GAP + 8, 26, 5, centered=(True, True, False))
    .translate((SPAN, 0, 0))
)
notch = (
    cq.Workplane("XY")
    .box(4, 30, 3.2, centered=(True, True, False))
    .translate((SPAN, 0, 1.8))
)
tab = tab.cut(notch)

result = a.union(b).union(tab)
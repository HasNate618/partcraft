import cadquery as cq

# ---------------- guitar pick box, print-in-place hinged lid ----------------
L, W = 68.0, 44.0          # outer footprint
R = 8.0                    # corner radius
BASE_H = 14.0              # base height
WALL = 2.4
FLOOR = 2.6
GAP = 0.4                  # lid / base clearance
LID_T = 3.4

# ---------------- base ----------------
base = (
    cq.Workplane("XY")
    .box(L, W, BASE_H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R)
)

cavity = (
    cq.Workplane("XY")
    .box(L - 2 * WALL, W - 2 * WALL, BASE_H - FLOOR, centered=(True, True, False))
    .translate((0, 0, FLOOR))
    .edges("|Z")
    .fillet(R - WALL)
)
base = base.cut(cavity)
base = base.edges("<Z").fillet(1.0)

# ---------------- lid ----------------
lid_top = BASE_H + GAP + LID_T
lid = (
    cq.Workplane("XY")
    .box(L, W, LID_T, centered=(True, True, False))
    .edges("|Z")
    .fillet(R)
    .edges(">Z")
    .fillet(1.2)
    .edges("<Z")
    .fillet(0.4)
    .translate((0, 0, BASE_H + GAP))
)

# pick-shaped grip recess in the lid top face
pick = (
    cq.Workplane("XY")
    .moveTo(-15.5, 10)
    .threePointArc((0, 12), (15.5, 10))
    .threePointArc((8.0, -2.0), (0, -16))
    .threePointArc((-8.0, -2.0), (-15.5, 10))
    .close()
    .extrude(1.0)
)
lid = lid.cut(pick.translate((0, 0, lid_top - 1.0)))

# front opening tab
tab = (
    cq.Workplane("XY")
    .box(22.0, 3.0, 1.6, centered=(True, True, False))
    .translate((0, -22.0, BASE_H + GAP + 0.15))
    .edges("|Z")
    .fillet(1.3)
)

# ---------------- living hinge web at the back ----------------
hinge = (
    cq.Workplane("XY")
    .box(50.0, 0.5, 3.0, centered=(True, True, False))
    .translate((0, 22.0, 12.9))
)

# ---------------- combine ----------------
result = base.union(lid).union(tab).union(hinge)
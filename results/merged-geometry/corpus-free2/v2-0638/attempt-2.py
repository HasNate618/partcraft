import cadquery as cq
import math

T = 4.0        # wall thickness
W = 100.0      # overall width (X)
BH = 8.0       # solid base thickness
H = 140.0      # total riser height

# ---------------- solid base (100 x 90 x 8) ----------------
base = (
    cq.Workplane("XY")
    .polyline([(-W/2, -48), (W/2, -48), (W/2, 42), (-W/2, 42)])
    .close()
    .extrude(BH)
    .edges("|Z and <Y")
    .fillet(10)
)

# ---------------- rear riser, 4 mm wall, full width ----------------
riser = (
    cq.Workplane("XY")
    .box(W, T, H - BH, centered=(True, True, False))
    .translate((0, 40, BH))          # back face Y=42, front face Y=38
    .edges(">Z").edges("|Y").fillet(10)
)

# ---------------- headphone hook ----------------
# 40 wide, projects 50 mm forward from riser front face (Y=38 -> Y=-12)
# underside slopes back at 40 deg -> prints with no support
HOOK_ANG = 40.0
hook = (
    cq.Workplane("YZ")
    .polyline([
        (38.0, H),
        (-12.0, H),
        (38.0, H - 8.0 - 50.0 * math.tan(math.radians(HOOK_ANG))),
    ])
    .close()
    .extrude(40)
    .translate((-20, 0, 0))
    .edges("|X and <Y").fillet(3.5)
)

# ---------------- phone dock: 70 deg backrest ----------------
INCL = math.radians(70.0)
dock = (
    cq.Workplane("YZ")
    .polyline([
        (21.0, BH),
        (38.0, BH),
        (38.0, BH + 17.0 * math.tan(INCL)),
    ])
    .close()
    .extrude(80)
    .translate((-40, 0, 0))
)

# ---------------- retaining lip -> gives the 15 mm deep ledge ----------------
# ledge floor runs from lip inner face Y=6 to incline root Y=21  (15 mm)
lip = (
    cq.Workplane("XY")
    .box(80, T, 14, centered=(True, True, False))
    .translate((0, 4, BH))
    .edges(">Z").fillet(1.2)
)

# ---------------- charging cable slot through solid base ----------------
slot = (
    cq.Workplane("XY")
    .box(12, 8, BH + 2, centered=(True, True, False))
    .translate((0, 14, -1))
)

result = (
    base.union(riser)
    .union(hook)
    .union(dock)
    .union(lip)
    .cut(slot)
    .clean()
)
import cadquery as cq
from math import tan, radians

T = tan(radians(12.0))
BT = 22.0        # base plate thickness / base top Z
TOPZ = 140.0     # backrest top
YB = -14.0       # backrest front face at base top

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .rect(110.0, 85.0)
    .extrude(BT)
    .edges("|Z")
    .fillet(14.0)
)

# ---------------- front retaining lip ----------------
lip = (
    cq.Workplane("XY")
    .box(76.0, 13.0, 16.0, centered=(True, True, False))
    .translate((0.0, -42.5 + 6.5, BT))
)
try:
    lip = lip.edges("|Z").fillet(6.0)
except Exception:
    pass
try:
    lip = lip.edges(">Z").fillet(4.0)
except Exception:
    pass

# ---------------- inclined backrest ----------------
h = TOPZ - BT
prof = [
    (YB, BT),
    (YB + h * T, TOPZ),
    (YB + h * T + 11.0, TOPZ),
    (YB + 11.0, BT),
]
back = (
    cq.Workplane("YZ")
    .polyline(prof)
    .close()
    .extrude(90.0)
    .translate((-45.0, 0.0, 0.0))
)
try:
    back = back.edges(">X or <X").fillet(4.0)
except Exception:
    pass
try:
    back = back.edges(">Z").fillet(3.5)
except Exception:
    pass

# ---------------- rear cable-lock tab ----------------
tab = (
    cq.Workplane("XY")
    .box(26.0, 8.5, 16.0, centered=(True, True, False))
    .translate((0.0, 42.5 + 4.25, 0.0))
)
try:
    tab = tab.edges("|Z and >Y").fillet(3.0)
except Exception:
    pass

body = base.union(lip).union(back).union(tab)

# ---------------- charging plug pocket ----------------
pocket = (
    cq.Workplane("XY")
    .box(26.0, 15.5, 13.0, centered=(True, True, False))
    .translate((0.0, (-29.5 - 14.0) / 2.0, 9.0))
)

# ---------------- cable tunnel to rear face ----------------
tunnel = (
    cq.Workplane("XY")
    .box(10.0, 71.0, 6.0, centered=(True, True, False))
    .translate((0.0, (-26.0 + 45.0) / 2.0, 3.0))
)

# ---------------- strain-relief hole + snap slit ----------------
cable_hole = (
    cq.Workplane("XZ")
    .center(0.0, 6.0)
    .circle(2.6)
    .extrude(20.0, both=True)
    .translate((0.0, 44.0, 0.0))
)
slit = (
    cq.Workplane("XY")
    .box(2.4, 12.0, 12.0, centered=(True, True, False))
    .translate((0.0, 47.0, 5.0))
)

result = body.cut(pocket).cut(tunnel).cut(cable_hole).cut(slit)

try:
    result = result.edges("<Z").chamfer(1.0)
except Exception:
    pass

result = result.val()
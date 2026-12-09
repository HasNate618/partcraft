import cadquery as cq
from cadquery.selectors import Selector


class XAbove(Selector):
    """pick every edge whose centroid lies further out than x"""

    def __init__(self, x):
        self.x = x

    def filter(self, objectList):
        return [o for o in objectList if o.Center().x > self.x]


# ---------------- parameters (mm) ----------------
BODY_D  = 12.0      # boss diameter
BODY_H  = 8.0       # boss height (nut body)
HOLE_D  = 5.0       # M6 tap-drill bore (tap M6 x 1.0)
WING_TH = 5.0       # wing thickness (across Y)
REACH   = 14.5      # wing reach from the axis (span 29 mm)
TIP_TOP = 13.5      # wing tip top height
TIP_BOT = 10.0      # wing tip bottom height
FIL_R   = 1.4       # wing edge rounding

# ---------------- boss ----------------
boss = cq.Workplane("XY").circle(BODY_D / 2).extrude(BODY_H)

# ---------------- wing (side silhouette drawn in the XZ plane) ----------------
under = [(0.0, 1.8), (4.5, 2.6), (8.5, 4.6), (11.5, 7.2), (13.8, 9.6), (REACH, TIP_BOT)]
over  = [(REACH, TIP_TOP), (11.5, 12.6), (7.0, 10.4), (3.0, 8.8), (0.0, 8.0)]

profile = (cq.Workplane("XZ")
           .moveTo(*under[0])
           .spline(under[1:])
           .lineTo(*over[0])
           .spline(over[1:])
           .close())

wing = profile.extrude(WING_TH / 2, both=True)
wing = wing.fillet(FIL_R, wing.edges().filter(lambda e: e.Center().x > 0.5))

nut = boss.union(wing).union(wing.mirror("YZ"))

# ---------------- bore ----------------
nut = nut.cut(cq.Workplane("XY").circle(HOLE_D / 2).extrude(30).translate((0, 0, -3)))

# lead-in chamfer on the bore, then a chamfer around the base
nut = nut.edges(cq.selectors.BoxSelector((-2.7, -2.7, -0.3), (2.7, 2.7, 0.3))).chamfer(0.5)
nut = nut.edges(cq.selectors.BoxSelector((-6.6, -6.6, -0.3), (6.6, 6.6, 0.3))).chamfer(1.0)

result = nut
import cadquery as cq
import math

# ---- parameters (mm) ----
W       = 210.0   # overall width
D       = 190.0   # overall depth (front lip face -> back edge)
T       = 6.0     # wall / deck thickness
ANG     = 20.0    # deck angle above horizontal
ZF      = 28.0    # deck top height at the front
LIP_T   = 8.0     # lip thickness (along depth)
LIP_TOP = 40.0    # top of the front lip

rad = math.radians(ANG)
tb  = T / math.cos(rad)                # vertical thickness of the tilted deck
ZB  = ZF + D * math.tan(rad)           # deck top height at the back
ZL  = ZF + LIP_T * math.tan(rad)       # deck top where the lip back face stands

# outer wedge: solid triangular side profile, extruded across the width
outer = (cq.Workplane("YZ")
         .polyline([(0, 0), (D, 0), (D, ZB), (LIP_T, ZL), (LIP_T, LIP_TOP), (0, LIP_TOP)])
         .close()
         .extrude(W))

# interior void: under the tilted deck, open at the bottom, front and back
void = (cq.Workplane("YZ")
        .polyline([(0, 0), (D, 0), (D, ZB - tb), (0, ZF - tb)])
        .close()
        .extrude(W - 2 * T)
        .translate((T, 0, 0)))

part = outer.cut(void)

# soften the deck rim and the lip edges that touch the laptop
class ByPred(cq.selectors.Selector):
    def __init__(self, pred):
        self.pred = pred

    def filter(self, objectList):
        return [o for o in objectList if self.pred(o)]


def deck_rim(e):
    c = e.Center()
    on_side = abs(c.x) < 0.05 or abs(c.x - W) < 0.05
    on_top = abs(c.z - (ZF + c.y * math.tan(rad))) < 0.3
    return on_side and on_top and c.y > LIP_T + 1.0


def lip_top(e):
    return abs(e.Center().z - LIP_TOP) < 0.05


part = part.edges(ByPred(deck_rim)).fillet(2.5)
part = part.edges(ByPred(lip_top)).fillet(2.0)

# print orientation: rest the flat back face on the build plate
result = part.rotate((0, 0, 0), (1, 0, 0), -90).translate((0, 0, D))
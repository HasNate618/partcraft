import cadquery as cq
import math

# ---- dimensions (mm) ----
W        = 110.0   # overall width
DEPTH    = 70.0    # footprint depth (front edge -> back edge)
HEIGHT   = 105.0   # overall height
BASE_T   = 8.0     # base / resting-ledge thickness
LEDGE_Y  = 20.0    # Y where the reclined phone face meets the ledge
INCL_TOP = 52.0    # Y where the reclined face reaches the top of the back wall
RIM_T    = 5.0     # front lip thickness
RIM_H    = 10.0    # how far the lip stands above the ledge
NOTCH_W  = 20.0    # charging-cable notch width in the lip

# closed profile in the YZ plane (Y = depth, Z = height)
outline = [
    (0.0,            0.0),              # front bottom
    (DEPTH,          0.0),              # back bottom
    (DEPTH,          HEIGHT),           # back top
    (INCL_TOP,       HEIGHT),           # top face front edge
    (LEDGE_Y,        BASE_T),           # bottom of the reclined back rest
    (RIM_T,          BASE_T),           # ledge / top of base
    (RIM_T,          BASE_T + RIM_H),   # back face of the front lip
    (0.0,            BASE_T + RIM_H),   # top of the front lip
]

stand = (
    cq.Workplane("YZ")
    .polyline(outline)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0.0, 0.0))
)

# cable notch through the middle of the front lip
notch = (
    cq.Workplane("XY")
    .box(NOTCH_W, 8.0, 11.5)
    .translate((0.0, 2.0, 13.75))
)
stand = stand.cut(notch)

# ---- soften the edges ----
class PredSelector(cq.selectors.Selector):
    """select the shapes whose bounding box matches a predicate"""
    def __init__(self, pred):
        super().__init__()
        self.pred = pred

    def filter(self, objectList):
        return [o for o in objectList if self.pred(o.BoundingBox())]


def along_x(bb, tol=0.4):
    return bb.ylen < tol and bb.zlen < tol


def along_z(bb, tol=0.4):
    return bb.xlen < tol and bb.ylen < tol


# round the two rear vertical corners
stand = stand.edges(
    PredSelector(lambda bb: along_z(bb) and abs(bb.ymax - DEPTH) < 0.4)
).fillet(8.0)

# round off the top of the back wall
stand = stand.edges(
    PredSelector(lambda bb: along_x(bb) and abs(bb.zmax - HEIGHT) < 0.4)
).fillet(4.0)

# round the top of the front lip
stand = stand.edges(
    PredSelector(lambda bb: along_x(bb) and abs(bb.zmax - (BASE_T + RIM_H)) < 0.4)
).fillet(2.0)

result = stand
import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W          = 180.0   # overall width (X)
BASE_D     = 120.0   # base depth (Y)
BASE_T     = 6.0     # base plate thickness
LIP_H      = 22.0    # front retaining lip height
LIP_T      = 8.0     # front retaining lip thickness
BACK_Y     = 27.0    # backrest front face, at base-top level
BACK_T     = 8.0     # backrest thickness measured horizontally
TILT       = 25.0    # backrest lean, degrees from vertical
H          = 160.0   # overall height

t25 = math.tan(math.radians(TILT))

# backrest front face reaches this Y at the top
y_top_front = BACK_Y + (H - BASE_T) * t25
y_top_back  = y_top_front + BACK_T

pts = [
    (0.0,           0.0),          # front bottom
    (0.0,           LIP_H),        # lip outer face up
    (LIP_T,         LIP_H),        # lip top
    (LIP_T,         BASE_T),       # lip inner face down to seat
    (BACK_Y,        BASE_T),       # seat, forward of backrest
    (y_top_front,   H),            # backrest front face (leaning back)
    (y_top_back,    H),            # backrest top
    (BACK_Y + BACK_T, BASE_T),     # backrest rear face down to base
    (BASE_D,        BASE_T),       # rear foot
    (BASE_D,        0.0),          # rear bottom
]

body = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W / 2.0, both=True)
)

# charging-cable relief: rounded notch in the top of the front lip
notch_r = 10.0
notch = (
    cq.Workplane("XZ")
    .center(0.0, LIP_H - 8.0 + notch_r)
    .circle(notch_r)
    .extrude(12.0)
    .translate((0.0, -2.0, 0.0))
)
body = body.cut(notch)

# soften the main outer edges that face the user
try:
    body = body.edges(
        cq.selectors.NearestToPointSelector((0, LIP_T, LIP_H))
    ).fillet(2.0)
except Exception:
    pass

result = body

# sanity: centre the part on X
result = result.translate((0, 0, 0))
import cadquery as cq
import math

W = 140.0          # width (left-right), holds phones in landscape up to ~135 mm
D = 90.0           # base depth front-to-back
H = 65.0           # height of the backrest ridge
TILT = 25.0        # backrest recline, degrees from vertical
LIP_T = 6.0        # front lip thickness (y)
LIP_H = 12.0       # front lip height
GROOVE_Y = 18.0    # y where the inclined backrest meets the base
TOP_FLAT = 6.0     # flat width on top of the ridge
NOTCH_W = 12.0     # charging cable notch width
NOTCH_D = 6.0      # charging cable notch depth
PAD_D = 16.0       # rubber pad recess diameter
PAD_H = 1.5        # rubber pad recess depth

tan_t = math.tan(math.radians(TILT))
y_ramp_top = GROOVE_Y + H * tan_t
y_top_back = y_ramp_top + TOP_FLAT

# side profile in (y, z)
pts = [
    (0.0, 0.0),                      # front bottom
    (D, 0.0),                        # back bottom
    (y_top_back, H),                 # top of ridge, back corner
    (y_ramp_top, H),                 # top of ridge, front corner
    (GROOVE_Y, 0.0),                 # bottom of inclined backrest
    (LIP_T, 0.0),                    # groove floor
    (LIP_T, LIP_H),                  # lip inner top
    (0.0, LIP_H),                    # lip outer top
]

body = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
)

# soften the two front vertical corners of the lip
body = body.edges(
    cq.selectors.BoxSelector((-W / 2 - 1, -1, 0), (-W / 2 + 1, 1, LIP_H + 1))
).edges(cq.selectors.BoxSelector((W / 2 - 1, -1, 0), (W / 2 + 1, 1, LIP_H + 1)))
try:
    body = body.fillet(5.0)
except Exception:
    pass

# round the ridge edges along the top
try:
    body = body.edges(
        cq.selectors.BoxSelector((-W / 2 - 1, y_ramp_top - 1, H - 1),
                                 (W / 2 + 1, y_top_back + 1, H + 1))
    ).fillet(2.0)
except Exception:
    pass

# charging cable notch in the lip
notch = (
    cq.Workplane("XY")
    .box(NOTCH_W, LIP_T + 4.0, NOTCH_D + 4.0)
    .translate((0, LIP_T / 2.0, LIP_H - NOTCH_D + (NOTCH_D + 4.0) / 2.0 - 2.0))
)
body = body.cut(notch)

# shallow recesses underneath for adhesive rubber feet
pad_pos = [(-52, 16), (52, 16), (-52, 74), (52, 74)]
pads = (
    cq.Workplane("XY")
    .pushPoints(pad_pos)
    .circle(PAD_D / 2.0)
    .extrude(PAD_H + 2.0)
    .translate((0, 0, -PAD_H))
)
body = body.cut(pads)

# small bottom chamfer for bed adhesion
body = body.edges(
    cq.selectors.BoxSelector((-W, -1, -0.5), (W, D + 1, 0.6))
).chamfer(0.6)

result = body
import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 180.0   # overall width (X)
BASE_D   = 112.0   # footprint depth (Y)
BASE_T   = 6.0     # base plate thickness
LIP_H    = 22.0    # front retaining lip height
LIP_T    = 8.0     # front retaining lip thickness
BACK_Y   = 27.0    # backrest front face, at seat level
BACK_T   = 7.0     # backrest thickness (horizontal)
TILT     = 25.0    # backrest lean, degrees off vertical
H        = 160.0   # overall height

tilt_r = math.radians(TILT)
t25 = math.tan(tilt_r)
y_top_front = BACK_Y + (H - BASE_T) * t25
y_top_back  = y_top_front + BACK_T

# ---------------- side profile (Y,Z), extruded across X ----------------
pts = [
    (0.0,           0.0),        # front bottom
    (0.0,           LIP_H),      # lip outer face
    (LIP_T,         LIP_H),      # lip top
    (LIP_T,         BASE_T),     # lip inner face -> seat
    (BACK_Y,        BASE_T),     # seat, in front of backrest
    (y_top_front,   H),          # backrest front face (leaning back)
    (y_top_back,    H),          # backrest top
    (BACK_Y + BACK_T, BASE_T),   # backrest rear face -> base
    (BASE_D,        BASE_T),     # rear foot
    (BASE_D,        0.0),        # rear bottom
]

body = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W / 2.0, both=True)
)

# charging cable relief: rounded notch in the middle of the front lip
notch = (
    cq.Workplane("XZ")
    .center(0.0, (LIP_H - 8.0) + 10.0)
    .circle(10.0)
    .extrude(12.0, both=True)
)
body = body.cut(notch)

# lightening / cable window through the backrest
L_mid = 90.0
cy = BACK_Y + L_mid * math.sin(tilt_r)
cz = BASE_T + L_mid * math.cos(tilt_r)
window = (
    cq.Workplane("XY")
    .box(100.0, 90.0, 40.0)
    .rotate((0, 0, 0), (1, 0, 0), 90.0 - TILT)
    .translate((0.0, cy, cz))
)
body = body.cut(window)

# ---------------- softening fillets ----------------
# inside corner where the backrest rear face meets the base (stress riser)
try:
    body = body.edges(
        cq.selectors.NearestToPointSelector((0.0, BACK_Y + BACK_T, BASE_T))
    ).fillet(5.0)
except Exception:
    pass

# rounded crown on the backrest
try:
    body = body.faces(">Z").edges().fillet(2.0)
except Exception:
    pass

# four outer vertical corners
for pt in [(-W / 2, 0.0, LIP_H / 2), (W / 2, 0.0, LIP_H / 2),
           (-W / 2, BASE_D, BASE_T / 2), (W / 2, BASE_D, BASE_T / 2)]:
    try:
        body = body.edges(cq.selectors.NearestToPointSelector(pt)).fillet(3.0)
    except Exception:
        pass

# recesses in the underside for self-adhesive rubber feet (anti-slip / protect worktop)
for px, py in [(-70.0, 16.0), (70.0, 16.0), (-70.0, 100.0), (70.0, 100.0)]:
    body = body.cut(
        cq.Workplane("XY")
        .center(px, py)
        .circle(6.0)
        .extrude(1.6)
    )

result = body
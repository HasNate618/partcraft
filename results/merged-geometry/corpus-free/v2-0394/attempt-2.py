import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 140.0   # width across the device (fits most 6-7" e-readers + cover)
D       = 82.0    # footprint depth on the table
T_BASE  = 8.0     # base plate thickness under the lip / back-rest
T_REAR  = 4.5     # thinner rear portion of the base
X_STEP  = 38.0    # where the base thins out
LIP_T   = 6.0     # front lip thickness
LIP_H   = 22.0    # lip height above the table
ANGLE   = 65.0    # recline of the reading surface (deg from horizontal)
PLATE_T = 6.0     # back-rest plate thickness (perpendicular)
H_TOP   = 105.0   # top of the back-rest plate
X0      = 13.0    # where the inclined face meets the base top

tanA = math.tan(math.radians(ANGLE))
sinA = math.sin(math.radians(ANGLE))

xf_top = X0 + (H_TOP - T_BASE) / tanA
xb_bot = X0 + PLATE_T / sinA
xb_top = xf_top + PLATE_T / sinA

profile = [
    (0.0, 0.0),
    (D, 0.0),
    (D, T_REAR),
    (X_STEP, T_REAR),
    (X_STEP, T_BASE),
    (xb_bot, T_BASE),
    (xb_top, H_TOP),
    (xf_top, H_TOP),
    (X0, T_BASE),
    (X0, LIP_H),
    (0.0, LIP_H),
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .extrude(W / 2.0, both=True)
)

# ---------------- soften the four outer vertical corners ----------------
try:
    body = body.edges(cq.selectors.BoxSelector((-1, -1, -1), (D + 1, W, 1.0), (True, True, False))).fillet(5.0)
except Exception as e:
    print("outline fillet skipped:", e)

# ---------------- cable pass-through notch in the lip ----------------
notch_w = 18.0
notch = (
    cq.Workplane("XY")
    .box(LIP_T + 2.0, notch_w, LIP_H - T_BASE + 1.0)
    .translate((LIP_T / 2.0, 0.0, T_BASE + (LIP_H - T_BASE + 1.0) / 2.0))
)
body = body.cut(notch)

# ---------------- soften the tops of the lip and of the back-rest ----------------
try:
    body = body.edges(">Z").fillet(1.5)
except Exception as e:
    print("top fillet skipped:", e)
try:
    lip_top = body.faces(">Z").faces(cq.selectors.BoxSelector((-1, -1, -1), (D + 1, W, 30.0))).edges()
    body = body.newObject([body.val()]).edges().fillet(0.1)  # no-op safety
except Exception:
    pass

result = body
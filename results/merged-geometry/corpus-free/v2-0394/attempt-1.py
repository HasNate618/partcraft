import cadquery as cq
import math

# ---------- parameters (mm) ----------
W        = 150.0   # width across the device (fits most 6-7" e-readers)
D        = 95.0    # depth of footprint on the table
T_BASE   = 8.0     # base plate thickness
LIP_T    = 8.0     # front lip thickness
LIP_H    = 22.0    # lip height above table
ANGLE    = 65.0    # recline of the reading surface, deg from horizontal
PLATE_T  = 8.0     # back-rest plate thickness (perpendicular)
H_TOP    = 110.0   # top of the back-rest plate

tanA = math.tan(math.radians(ANGLE))
sinA = math.sin(math.radians(ANGLE))

x0 = 15.0                              # where the incline meets the base top
z0 = T_BASE
xf_top = x0 + (H_TOP - z0) / tanA      # front face of incline, top point
xb_bot = x0 + PLATE_T / sinA           # back face of incline, bottom point
xb_top = xf_top + PLATE_T / sinA       # back face of incline, top point

profile = [
    (0.0, 0.0),
    (D, 0.0),
    (D, T_BASE),
    (xb_bot, T_BASE),
    (xb_top, H_TOP),
    (xf_top, H_TOP),
    (x0, T_BASE),
    (x0, LIP_H),
    (0.0, LIP_H),
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .extrude(W / 2.0, both=True)
)

# ---------- cable pass-through notch in the lip ----------
notch_w = 18.0
notch = (
    cq.Workplane("XY")
    .box(LIP_T + 2.0, notch_w, LIP_H - T_BASE + 1.0)
    .translate((LIP_T / 2.0, 0.0, T_BASE + (LIP_H - T_BASE + 1.0) / 2.0))
)
body = body.cut(notch)

# ---------- soften vertical corners of the footprint ----------
try:
    body = body.edges(
        cq.selectors.BoxSelector((-1, -1, -1), (D + 1, W, T_BASE + 0.5))
    ).edges("|Z").fillet(3.0)
except Exception as e:
    print("fillet skipped:", e)

result = body
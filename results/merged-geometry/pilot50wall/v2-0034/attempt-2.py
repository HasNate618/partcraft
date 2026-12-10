import cadquery as cq

# --- Overall envelope -------------------------------------------------
L = 200.0          # length along X (wheel rolls in along this axis)
W = 80.0           # base width along Y
H = 40.0           # overall height
BASE_T = 10.0      # solid weighted base plate thickness

# --- V-slot -----------------------------------------------------------
V_HALF_BOT = 10.0                    # 20 mm flat at the bottom of the V
V_HALF_TOP = 30.0                    # 60 mm opening at the top
# slot depth = H - BASE_T = 30 mm

# --- 5 mm walls (6 mm top land, thickening toward the base) -----------
OUT_TOP = 36.0
OUT_BOT = 20.0

R = 2.0            # edge rounding

# Closed cross-section in the YZ plane (local x = Y, local y = Z), CCW
pts = [
    (-W/2, 0.0),
    ( W/2, 0.0),
    ( W/2, BASE_T),
    ( OUT_BOT, BASE_T),
    ( OUT_TOP, H),
    ( V_HALF_TOP, H),
    ( V_HALF_BOT, BASE_T),
    (-V_HALF_BOT, BASE_T),
    (-V_HALF_TOP, H),
    (-OUT_TOP, H),
    (-OUT_BOT, BASE_T),
    (-W/2, BASE_T),
]

body = cq.Workplane("YZ").polyline(pts).close().extrude(L).translate((-L/2, 0, 0))

# round all the longitudinal edges for a print-friendly, tire-friendly form
result = body.edges("|X").fillet(R)
import cadquery as cq
import math

W = 350.0      # overall width  (X)
D = 260.0      # overall depth  (Y), y=0 at the front
H = 120.0      # overall height at the back (Z)
ANG = 30.0     # incline angle from horizontal

TOP_T = 6.0    # inclined top plate thickness
LIP_H = 10.0   # front lip height
LIP_T = 8.0    # front lip wall thickness (depth)
SIDE_T = 4.0   # side wall thickness
BACK_T = 6.0   # back wall thickness

t = math.tan(math.radians(ANG))
vth = TOP_T / math.cos(math.radians(ANG))   # vertical thickness of the inclined plate

# ---- outer wedge profile in the Y-Z plane -------------------------------
y_knee = LIP_T + (H - vth) / t              # incline meets the flat back top
outer_pts = [
    (0.0, 0.0),
    (0.0, LIP_H),          # front face of the lip
    (LIP_T, LIP_H),        # top of the lip (10 mm)
    (LIP_T, vth),          # lip inner face, down to the plate top surface
    (y_knee, H),           # 30 deg incline up to 120 mm
    (D, H),                # flat back tray top
    (D, 0.0),
]
outer = cq.Workplane("YZ").polyline(outer_pts).close().extrude(W)

# ---- inner cavity: open underneath, leaves 4 mm sides / 6 mm back wall --
y_tray = LIP_T + (H - TOP_T) / t            # plate underside meets tray underside
cav_pts = [
    (LIP_T, -12.0),
    (LIP_T, 0.0),          # plate underside starts at ground level -> no rocking
    (y_tray, H - TOP_T),
    (D - BACK_T, H - TOP_T),
    (D - BACK_T, -12.0),
]
cav = (
    cq.Workplane("YZ")
    .polyline(cav_pts)
    .close()
    .extrude(W - 2 * SIDE_T)
    .translate((SIDE_T, 0.0, 0.0))
)

result = outer.cut(cav)
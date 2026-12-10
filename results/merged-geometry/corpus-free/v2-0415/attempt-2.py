import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
LEAN_DEG = 20.0      # tablet leans back 20 deg from vertical
W        = 150.0     # width of stand
BASE_T   = 10.0      # base slab thickness
SEAT_Z   = 18.0      # height of the bottom of the V-seat
TOP_Z    = 95.0      # top of the back panel
VY       = 64.0      # y of the V corner (where tablet bottom-edge sits)
PANEL_T  = 12.8      # back panel thickness
LEDGE    = 20.0      # length of the seat ledge (perpendicular to panel)
EDGE_R   = 4.0       # radius of the width-wise edges
SIDE_R   = 2.5       # radius of the side-face outline edges

a = math.radians(LEAN_DEG)
s, c = math.sin(a), math.cos(a)

# ---------------- side profile (y, z) ----------------
front_y = VY + LEDGE * c                      # front face of the stand
front_z = SEAT_Z + LEDGE * s                  # top of the front lip
p_top   = (VY - (TOP_Z - SEAT_Z) * s / c, TOP_Z)          # panel front, top
b_top   = (p_top[0] - PANEL_T * c, p_top[1] - PANEL_T * s)  # panel back, top
u       = (b_top[1] - BASE_T) / c
b_base  = (b_top[0] + u * s, BASE_T)          # panel back meets base top

pts = [
    (0.0, 0.0),
    (front_y, 0.0),
    (front_y, front_z),
    (VY, SEAT_Z),
    p_top,
    b_top,
    b_base,
    (0.0, BASE_T),
]

body = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
)

# soften the profile corners (edges running across the full width)
try:
    body = body.edges("|X").fillet(EDGE_R)
except Exception:
    pass

# soften the two side-face outlines
try:
    sol = body.val()
    es = [e for e in sol.Edges() if abs(abs(e.Center().x) - W / 2.0) < 1e-3]
    body = cq.Workplane(obj=sol.fillet(SIDE_R, es))
except Exception:
    pass

result = body
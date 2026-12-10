import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 230.0   # overall width  (X) - holds A4 / Letter sideways
D        = 85.0    # base depth     (Y)
BASE_T   = 6.0     # base plate thickness
LIP_T    = 8.0     # front lip thickness
LIP_H    = 22.0    # front lip height above desk
TILT     = 12.0    # backrest lean back from vertical (deg)
PANEL_H  = 165.0   # backrest height above base top
PANEL_T  = 6.5     # backrest thickness (perpendicular)

t = math.tan(math.radians(TILT))
c = math.cos(math.radians(TILT))

top_z        = BASE_T + PANEL_H          # 136.0
outer_top_y  = D + PANEL_H * t           # 112.64
inner_top_y  = outer_top_y - PANEL_T / c # 102.42
inner_base_y = inner_top_y - PANEL_H * t #  74.78

# ---------------- side profile (Y,Z) ----------------
pts = [
    (0.0, 0.0),           # front bottom
    (D, 0.0),             # rear bottom
    (outer_top_y, top_z), # rear top of backrest
    (inner_top_y, top_z), # front top of backrest
    (inner_base_y, BASE_T),  # backrest inner face meets base top
    (LIP_T, BASE_T),      # lip inner face meets base top
    (LIP_T, LIP_H),       # lip inner top
    (0.0, LIP_H),         # lip outer top
]

body = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
)

# ---------------- helper: fillet the X-parallel edge nearest (y,z) ----------------
def fillet_at(wp, spots, radius):
    boxes = [cq.selectors.BoxSelector((-W, y - 1.5, z - 1.5), (W, y + 1.5, z + 1.5))
             for (y, z) in spots]
    for b in boxes:
        wp = wp.edges(b).fillet(radius)
    return wp

# concave junctions along the base top plate
body = fillet_at(body, [(inner_base_y, BASE_T), (LIP_T, BASE_T)], 4.0)
# rounded top of the backrest
body = fillet_at(body, [(outer_top_y, top_z), (inner_top_y, top_z)], 3.0)
# rounded front lip
body = fillet_at(body, [(0.0, LIP_H)], 3.0)
body = fillet_at(body, [(LIP_T, LIP_H)], 2.0)

# ---------------- two lightening windows in the backrest ----------------
zc = BASE_T + PANEL_H / 2.0                       # 71.0
inner_y_at_zc = inner_base_y + (zc - BASE_T) * t  # inner face y at that height
# place the cutter on the panel mid-surface (inner face pushed in by PANEL_T/2)
cy = inner_y_at_zc + (PANEL_T / 2.0) * c
cz = zc - (PANEL_T / 2.0) * math.sin(math.radians(TILT))

win = (
    cq.Workplane("XY")
    .box(64.0, 40.0, 74.0)
    .edges("|Y")
    .fillet(12.0)
    .rotate((0, 0, 0), (1, 0, 0), -TILT)
)

for xc in (-54.0, 54.0):
    body = body.cut(win.translate((xc, cy, cz)))

result = body
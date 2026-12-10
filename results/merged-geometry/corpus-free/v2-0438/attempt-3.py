import cadquery as cq
import math

# ---- parameters (mm) ----
W       = 76.0     # width of stand (Y)
BASE_Z  = 8.0      # base plate thickness
TILT    = 15.0     # backrest lean from vertical (deg)
T       = 8.0      # backrest plate thickness
BX      = -34.0    # x of backrest front face at base top (the phone "seat")
TOP_Z   = 100.0    # top height of backrest
X_FRONT = -58.0    # front edge of base
X_BACK  = 30.0     # rear edge of base
LIP_T   = 8.0      # lip thickness
LIP_H   = 18.0     # lip top height (from bed)

tr = math.radians(TILT)
dx = math.tan(tr)

# backrest front face: line through (BX, BASE_Z) leaning back at TILT
top_front = (BX + (TOP_Z - BASE_Z) * dx, TOP_Z)
# back face = front face offset by T perpendicular (backwards/up-normal)
ox, oz = T * math.cos(tr), -T * math.sin(tr)
top_back = (top_front[0] + ox, top_front[1] + oz)
# where the back face crosses the base top plane
bx_back = BX + ox + (BASE_Z - (BASE_Z + oz)) * dx

pts = [
    (X_FRONT, 0.0),               # front bottom
    (X_BACK,  0.0),               # rear bottom
    (X_BACK,  BASE_Z),            # rear top of base
    (bx_back, BASE_Z),            # base top, foot of backrest back face
    top_back,                     # top of backrest (rear)
    top_front,                    # top of backrest (front)
    (BX, BASE_Z),                 # backrest front face -> base top (seat corner)
    (X_FRONT + LIP_T, BASE_Z),    # base top up to lip inner face
    (X_FRONT + LIP_T, LIP_H),     # lip inner top
    (X_FRONT, LIP_H),             # lip outer top
]

wp = cq.Workplane("XZ").moveTo(*pts[0])
for p in pts[1:]:
    wp = wp.lineTo(*p)

solid = wp.close().extrude(W).translate((0, W / 2.0, 0))


def near(x, y, z0, z1, r=1.0):
    return cq.selectors.BoxSelector((x - r, y - r, z0), (x + r, y + r, z1))


# outer vertical corners: front (base + lip) and rear foot
for sx in (X_FRONT, X_BACK):
    for sy in (-W / 2.0, W / 2.0):
        solid = solid.edges(near(sx, sy, -1, 200)).fillet(6.0)

# rounded top of the backrest
solid = solid.edges(
    cq.selectors.BoxSelector((-40, -W / 2.0 - 1, 96.0), (10, W / 2.0 + 1, TOP_Z + 1))
).fillet(3.0)

# soften the concave joint where the backrest back face meets the base top
solid = solid.edges(
    cq.selectors.BoxSelector(
        (bx_back - 4, -W / 2.0 - 1, BASE_Z - 2), (bx_back + 4, W / 2.0 + 1, BASE_Z + 2)
    )
).fillet(3.0)

result = solid
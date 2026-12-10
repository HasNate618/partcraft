import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
tilt      = math.radians(10.0)   # backrest lean from vertical
W         = 184.0                # overall width
rail_t    = 8.0                  # side cradle rail thickness
base_t    = 6.0                  # base plate / floor thickness
front_y   = 24.0                 # base front edge
lip_front_y = 0.0                # front lip front face
lip_back_y  = -14.0              # front lip back face
lip_top_z   = 18.0               # front lip top
floor_back_y = -30.0             # slot floor back edge = backrest face bottom
rest_top_z   = 88.0              # backrest top height
back_t       = 10.0              # backrest thickness (perpendicular)
rail_top_z   = 30.0              # side rail height

tan_t = math.tan(tilt)
cos_t = math.cos(tilt)
off   = back_t / cos_t

y_rest_top = floor_back_y - (rest_top_z - base_t) * tan_t
y_back_top = y_rest_top - off
y_back_bot = floor_back_y - off - base_t * tan_t

# ---------------- main wedge profile (YZ plane) ----------------
pts = [
    (front_y,        0.0),
    (front_y,        base_t),
    (lip_front_y,    base_t),
    (lip_front_y,    lip_top_z),
    (lip_back_y,     lip_top_z),
    (lip_back_y,     base_t),
    (floor_back_y,   base_t),
    (y_rest_top,     rest_top_z),
    (y_back_top,     rest_top_z),
    (y_back_bot,     0.0),
]

body = cq.Workplane("YZ").polyline(pts).close().extrude(W / 2.0, both=True)

# ---------------- side cradle rails ----------------
def bbox(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

rail_R = bbox(W / 2.0 - rail_t, W / 2.0, -36.0, lip_front_y, base_t, rail_top_z)
rail_L = bbox(-W / 2.0, -(W / 2.0 - rail_t), -36.0, lip_front_y, base_t, rail_top_z)

result = body.union(rail_R).union(rail_L)

# ---------------- cable notch in the front lip ----------------
notch = bbox(-9.0, 9.0, lip_back_y - 1.0, lip_front_y + 1.0, 10.0, lip_top_z + 1.0)
result = result.cut(notch)

# ---------------- soften corners ----------------
result = result.faces(">Y").edges("|Z").fillet(4.0)

result = result.clean()
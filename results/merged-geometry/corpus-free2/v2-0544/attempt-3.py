import cadquery as cq
import math

W, D, H = 90.0, 70.0, 110.0
base_t = 6.0
wall = 3.0
lip_h = 8.0
ang = math.radians(72.0)
slot = 14.0
cable_w = 6.0

t = math.tan(math.pi / 2.0 - ang)   # horizontal run per unit height on a 72 deg face
sn = math.sin(ang)

z0 = base_t

# front face of the phone-rest panel, measured at the top of the base plate
y_rest = 18.0
run = (H - z0) * t
yf_top = y_rest + run
yb_bot = y_rest + wall / sn
yb_top = yf_top + wall / sn


def yz(pts, length, xoff=0.0):
    wp = cq.Workplane("YZ").polyline(pts).close().extrude(length)
    if xoff:
        wp = wp.translate((xoff, 0, 0))
    return wp


# side fins: front edge of the fin is itself raked back at 72 deg
side_l = yz([(0.0, z0), (run, H), (yb_top, H), (yb_bot, z0)], wall)
side_r = side_l.translate((W - wall, 0, 0))

# leaning back panel (3 mm perpendicular) - its front face is the phone rest
panel = yz([(y_rest, z0), (yf_top, H), (yb_top, H), (yb_bot, z0)], W)

# front lip, rear face parallel to the rest face, giving a 14 mm phone slot
lip_yb = y_rest - slot / sn
lip_yt = lip_yb + lip_h * t
lip = yz([(0.0, z0), (0.0, z0 + lip_h), (lip_yt, z0 + lip_h), (lip_yb, z0)], W)

base = cq.Workplane("XY").box(W, D, base_t).translate((W / 2, D / 2, base_t / 2))

body = base.union(lip).union(panel).union(side_l).union(side_r)

# cable channel: 6 mm wide, 3 mm deep groove in the base top, open at the back
groove = (cq.Workplane("XY").box(cable_w, D - 16.0, 3.0)
          .translate((W / 2, (16.0 + D) / 2, z0 - 1.5)))
body = body.cut(groove)

# soften the top rim
body = body.edges(">Z").fillet(1.0)

# round the four outer upright corners of base / lip
for pt in [(0, 0), (W, 0), (0, D), (W, D)]:
    try:
        body = body.edges("|Z").edges(cq.NearestToPointSelector((pt[0], pt[1], 3.0))).fillet(2.5)
    except Exception:
        pass

# soften the front lip top edges
try:
    body = body.edges(cq.selectors.BoxSelector((-1, -1, 13.6), (W + 1, 7.0, 14.4))).fillet(1.0)
except Exception:
    pass

result = body
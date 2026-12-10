import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W, D, H = 110.0, 80.0, 95.0     # overall width (X), depth (Y), height (Z)
ANG = 25.0                      # front support face lean-back angle from vertical
WALL = 5.0                      # wall / lip thickness
BASE_H = 15.0                   # base height (deck level)
LIP_H = 10.0                    # lip height above the deck
SLOT_W = 12.0                   # phone slot width (Y measured at deck level)
CH_W, CH_D = 8.0, 5.0           # cable channel width / depth
WP_D, WP_H = 30.0, 15.0         # weight pocket diameter / height

ar = math.radians(ANG)
t, s, c = math.tan(ar), math.sin(ar), math.cos(ar)

z_deck = BASE_H                 # 15  deck (slot floor) height
z_lip = BASE_H + LIP_H          # 25  lip top
y_inc = WALL + SLOT_W           # 17  incline meets the deck
y_top = y_inc + (H - z_deck) * t   # 54.3 incline meets the top face
xc = W / 2.0

# ---------------- body: YZ profile extruded across the width ----------------
prof = [(0, 0), (0, z_lip), (WALL, z_lip), (WALL, z_deck),
        (y_inc, z_deck), (y_top, H), (D, H), (D, 0)]
body = cq.Workplane("YZ").polyline(prof).close().extrude(W)

# ---------------- weighted hollow base: Ø30 x 15 pocket, open at the bottom ----------------
cyl_h = WP_H - 2.0                                   # straight part 13 mm tall
body = body.cut(cq.Workplane("XY").workplane(offset=-1.0)
                .center(xc, D / 2).circle(WP_D / 2).extrude(cyl_h + 1.0))
body = body.cut(cq.Solid.makeCone(WP_D / 2, 8.0, 2.0,
                                  cq.Vector(xc, D / 2, cyl_h), cq.Vector(0, 0, 1)))

# ---------------- 8 mm cable channel: up the back, over the top, down the incline to the deck ----------------
px, pz = y_inc + CH_D * c, z_deck - CH_D * s         # point on the channel floor line
cx = px + (z_deck - pz) / c * s                      # floor meets deck level
dx = px + (H - CH_D - pz) / c * s                    # floor meets underside of top
ix = y_inc + (H + 2 - z_deck) * t                    # incline extended past the top
ch = [(y_inc, z_deck), (cx, z_deck), (dx, H - CH_D),
      (D - CH_D, H - CH_D), (D - CH_D, -2), (D + 2, -2),
      (D + 2, H + 2), (ix, H + 2)]
body = body.cut(cq.Workplane("YZ").polyline(ch).close().extrude(CH_W)
                .translate((xc - CH_W / 2, 0, 0)))

# ---------------- soft outer corners ----------------
def pick(pt):
    return cq.selectors.NearestToPointSelector(pt)

body = body.edges(pick((0, D, 40))).fillet(10.0)      # left back vertical edge
body = body.edges(pick((W, D, 40))).fillet(10.0)      # right back vertical edge
body = body.edges(pick((0, 0, 12))).fillet(2.0)       # left lip corner
body = body.edges(pick((W, 0, 12))).fillet(2.0)       # right lip corner
body = body.edges(pick((0, 68, H))).fillet(4.0)       # left top side edge
body = body.edges(pick((W, 68, H))).fillet(4.0)       # right top side edge

result = body
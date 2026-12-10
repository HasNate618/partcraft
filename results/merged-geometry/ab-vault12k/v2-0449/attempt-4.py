import cadquery as cq
from math import cos, sin, radians

# ---------------- Parameters (mm) ----------------
BASE_D    = 120.0      # round base diameter
BASE_T    = 10.0       # base thickness
POST_D    = 16.0       # vertical post diameter
POST_R    = POST_D / 2.0
H_TOTAL   = 280.0      # overall height

SAD_RIN   = 25.0       # saddle curve radius (inner)
SAD_WALL  = 5.0        # saddle wall thickness
SAD_ROUT  = SAD_RIN + SAD_WALL     # 30 mm outer
SAD_LEN   = 90.0       # saddle width (along Y)

HOOK_Z    = 120.0      # hook height above base
HOOK_PROJ = 15.0       # hook projection past post surface
HOOK_R    = 4.5
HOOK_ANG  = 30.0       # tilt above horizontal
BALL_R    = 6.0

# ---------------- Base ----------------
result = cq.Workplane("XY").cylinder(BASE_T, BASE_D / 2.0)

# ---------------- Post ----------------
post_top = H_TOTAL - SAD_RIN - 0.4          # 254.6 : embedded in saddle wall
result = result.union(
    cq.Workplane("XY").workplane(offset=BASE_T)
      .circle(POST_R).extrude(post_top - BASE_T)
)

# ---------------- Saddle: half-pipe trough, opens up, rims at z=280 ----------------
sad = (cq.Workplane("XZ")
       .moveTo(SAD_ROUT, 0).lineTo(SAD_RIN, 0)
       .threePointArc((0, -SAD_RIN), (-SAD_RIN, 0))
       .lineTo(-SAD_ROUT, 0)
       .threePointArc((0, -SAD_ROUT), (SAD_ROUT, 0))
       .close()
       .extrude(SAD_LEN / 2.0, both=True)
       .translate((0, 0, H_TOTAL)))
result = result.union(sad)

# ---------------- Support gusset under the saddle (printable underside) ----------------
fin = (cq.Workplane("YZ")
       .moveTo(-SAD_LEN / 2, 252.0).lineTo(SAD_LEN / 2, 252.0)
       .lineTo(5.0, 208.0).lineTo(-5.0, 208.0)
       .close()
       .extrude(3.0, both=True))
result = result.union(fin)

# ---------------- Cable hook on the back (-Y) of the post ----------------
ang   = radians(HOOK_ANG)
reach = POST_R + HOOK_PROJ                  # 23 mm from post axis
peg = (cq.Workplane("XY").circle(HOOK_R).extrude(reach)
       .rotate((0, 0, 0), (1, 0, 0), 90.0 - HOOK_ANG)
       .translate((0, 0, HOOK_Z)))
tip  = (0.0, -cos(ang) * reach, HOOK_Z + sin(ang) * reach)
ball = cq.Workplane("XY").sphere(BALL_R).translate(tip)
result = result.union(peg).union(ball)

# ---------------- Fillets / chamfer ----------------
sel = cq.selectors.NearestToPointSelector

def circle_at(radius, z):
    """predicate: full circular edge of given radius lying at height z"""
    def f(e):
        bb = e.BoundingBox()
        c = e.Center()
        return (abs(c.z - z) < 0.05
                and abs((bb.xmax - bb.xmin) - 2.0 * radius) < 0.3)
    return f

result = result.edges(sel((POST_R, 0, BASE_T))).fillet(5.0)                    # post root blend
result = result.edges().filter(circle_at(BASE_D / 2, BASE_T)).fillet(2.5)      # base top rim
result = result.edges().filter(circle_at(BASE_D / 2, 0.0)).chamfer(1.0)        # base bottom rim

result = result.clean()
import cadquery as cq
import math

# ---------------------------------------------------------------- parameters
W        = 226.0                # overall width  (X)
D        = 104.0                # base depth     (Y)
T        = 6.0                  # base thickness (Z)
H        = 205.0                # overall height (Z)
LEAN     = 18.0                 # back-panel lean from vertical (deg)
k        = math.tan(math.radians(LEAN))
YF0      = 24.0                 # panel front face at z = T
DY       = 5.3                  # panel thickness measured along Y (~5 mm normal)
LIP_D    = 12.0                 # front lip depth
LIP_H    = 22.0                 # front lip height
R        = 8.0                  # plan-view corner radius
GZ       = 45.0                 # gusset top height
GDY      = 38.0                 # gusset horizontal reach
TAPER_Z  = 26.0                 # taper starts above the front lip
TOP_HW   = 90.0                 # half width at the top of the back panel

def yf(z):    # panel front face y at height z
    return YF0 + k * (z - T)

def yb(z):    # panel back face y at height z
    return yf(z) + DY

# ---------------------------------------------------------------- base plate
base = cq.Workplane("XY").box(W, D, T, centered=(True, False, False))

# ---------------------------------------------------------------- front lip
lip = cq.Workplane("XY").box(W, LIP_D, LIP_H, centered=(True, False, False))

# ---------------------------------------------------------------- leaned back panel
panel = (cq.Workplane("YZ")
         .polyline([(yf(0), 0.0), (yb(0), 0.0), (yb(H), H), (yf(H), H)])
         .close()
         .extrude(W)
         .translate((-W / 2.0, 0.0, 0.0)))

# ---------------------------------------------------------------- rear buttress ribs
gpts = [(yb(0), 0.0), (yb(GZ) + GDY, 0.0), (yb(GZ) + 10.0, GZ), (yb(GZ), GZ)]
rib_r = cq.Workplane("YZ").polyline(gpts).close().extrude(6.0).translate((96.0, 0.0, 0.0))
rib_l = cq.Workplane("YZ").polyline(gpts).close().extrude(6.0).translate((-102.0, 0.0, 0.0))

body = base.union(lip).union(panel).union(rib_r).union(rib_l)

# ---------------------------------------------------------------- tapered silhouette
taper = (cq.Workplane("XZ")
         .polyline([(-W / 2.0, 0.0), (W / 2.0, 0.0), (W / 2.0, TAPER_Z),
                    (TOP_HW, H + 10.0), (-TOP_HW, H + 10.0), (-W / 2.0, TAPER_Z)])
         .close()
         .extrude(300.0, both=True))
body = body.intersect(taper)

# ---------------------------------------------------------------- rounded plan corners
trim = (cq.Workplane("XY").center(0, D / 2.0).rect(W, D).extrude(H + 20.0))
trim = trim.edges("|Z").fillet(R)

body = body.intersect(trim)

# ---------------------------------------------------------------- lightening slot in base
slot = (cq.Workplane("XY").center(0.0, 62.0).rect(170.0, 52.0)
        .extrude(30.0, both=True))
slot = slot.edges("|Z").fillet(10.0)
body = body.cut(slot)

# ---------------------------------------------------------------- soften the top edge
result = body.edges(">Z").fillet(2.0)
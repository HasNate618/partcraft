import cadquery as cq
import math

# ---------------------------------------------------------------- parameters
W       = 226.0                 # overall width  (X)
T       = 6.0                   # base thickness
D       = 112.0                 # base depth    (Y)
H       = 232.0                 # overall height (Z)
LEAN    = 18.0                  # back-panel lean from vertical (deg)
k       = math.tan(math.radians(LEAN))
YF0     = 24.0                  # panel front face at z = T
DY      = 6.3                   # panel thickness measured in Y
LIP_D   = 12.0                  # front lip depth
LIP_H   = 26.0                  # front lip height
R       = 8.0                   # plan-view corner radius
GZ      = 45.0                  # gusset top height
GDY     = 39.0                  # gusset horizontal reach

def yf(z):   # panel front face y at height z
    return YF0 + k * (z - T)

def yb(z):   # panel back face y at height z
    return yf(z) + DY

# ---------------------------------------------------------------- base + lip
base = cq.Workplane("XY").box(W, D, T, centered=(True, False, False))
lip  = cq.Workplane("XY").box(W, LIP_D, LIP_H, centered=(True, False, False))

# ---------------------------------------------------------------- leaned back panel
panel = (cq.Workplane("YZ")
         .polyline([(yf(0), 0.0), (yb(0), 0.0), (yb(H), H), (yf(H), H)])
         .close()
         .extrude(W)
         .translate((-W / 2.0, 0.0, 0.0)))

# ---------------------------------------------------------------- rear gussets (45 deg)
gpts = [(yb(0), 0.0), (yb(GZ) + GDY, 0.0), (yb(GZ), GZ)]
gus_r = (cq.Workplane("YZ").polyline(gpts).close().extrude(6.0)
         .translate((W / 2.0 - 6.0, 0.0, 0.0)))
gus_l = (cq.Workplane("YZ").polyline(gpts).close().extrude(6.0)
         .translate((-W / 2.0, 0.0, 0.0)))

body = base.union(lip).union(panel).union(gus_r).union(gus_l)

# ---------------------------------------------------------------- rounded plan corners
trim = (cq.Workplane("XY").center(0, D / 2.0).rect(W, D).extrude(H + 20.0))
trim = trim.edges("|Z").fillet(R)

result = body.intersect(trim)
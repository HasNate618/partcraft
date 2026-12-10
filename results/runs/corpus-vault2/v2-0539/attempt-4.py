import cadquery as cq
from math import cos, sin, radians

# ---------------- parameters (mm) ----------------
BASE_D, BASE_H = 75.0, 35.0      # cup-holder base
STEM_TOP       = 175.0           # base (35) + stem (140)
TILT           = 70.0            # cradle angle from horizontal
CRADLE_W       = 80.0            # cradle width
WALL           = 4.0             # wall thickness
LIP_H          = 10.0            # lip protrusion from the cradle face
CRADLE_BOT     = 85.0            # height of the cradle's lower edge

a = radians(TILT)
U = cq.Vector(-cos(a), 0.0, sin(a))   # cradle in-plane "up"
N = cq.Vector( sin(a), 0.0, cos(a))   # cradle face normal (forward + up)
uz, nz = U.z, N.z

# ---------------- base: cylinder with chamfered rims ----------------
r, ch = BASE_D / 2.0, 2.0
bot = cq.Workplane("XY").circle(r - ch).workplane(offset=ch).circle(r).loft()
mid = (cq.Workplane("XY").workplane(offset=1.0).circle(r)
       .workplane(offset=BASE_H - 2.0).circle(r).loft())
top = (cq.Workplane("XY").workplane(offset=BASE_H - ch).circle(r)
       .workplane(offset=ch).circle(r - ch).loft())
base = bot.union(mid).union(top)
relief = (cq.Workplane("XY").circle(33.5)
          .workplane(offset=25.0).circle(8.5).loft())     # self-supporting hollow
base = base.cut(relief)

# ---------------- stem: tapered blade ----------------
stem = (cq.Workplane("XY")
        .workplane(offset=BASE_H - 3.0).rect(24.0, 48.0)
        .workplane(offset=STEM_TOP - (BASE_H - 3.0)).rect(10.0, 24.0)
        .loft(combine=True))

# ---------------- cradle at 70 deg ----------------
z_top_back = STEM_TOP - WALL * nz          # cradle's top front corner lands on 175
# stem back face: tapered plane through (-12, 32) and (-5, 175)
x_back = -12.0 + 7.0 * (z_top_back - (BASE_H - 3.0)) / (STEM_TOP - (BASE_H - 3.0))
O = cq.Vector(x_back, 0.0, z_top_back)     # stem top-back corner
ramp = cq.Plane(origin=O, xDir=U, normal=N)
stem = stem.cut(cq.Workplane(ramp).rect(600, 600).extrude(300))

t_bot = (CRADLE_BOT - z_top_back) / uz     # negative
plate = (cq.Workplane(cq.Plane(origin=O + U * (t_bot / 2.0), xDir=U, normal=N))
         .rect(-t_bot, CRADLE_W).extrude(WALL))
lip = (cq.Workplane(cq.Plane(origin=O + U * t_bot, xDir=U, normal=N))
       .rect(2.0 * WALL, CRADLE_W).extrude(WALL + LIP_H))

# ---------------- one piece ----------------
result = base.union(stem).union(plate).union(lip)
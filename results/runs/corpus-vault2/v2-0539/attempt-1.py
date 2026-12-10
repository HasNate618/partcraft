import cadquery as cq
from math import cos, sin, radians

# ---------------- parameters (mm) ----------------
BASE_D     = 75.0     # cup-holder base diameter
BASE_H     = 35.0     # base height
STEM_TOP   = 175.0    # base (35) + stem (140)
TILT       = 70.0     # cradle angle from horizontal
CRADLE_W   = 80.0     # cradle width
WALL       = 4.0      # wall thickness
LIP_H      = 10.0     # lip protrusion from the cradle face
CRADLE_BOT = 85.0     # height of the cradle's lower edge

a = radians(TILT)
U = cq.Vector(-cos(a), 0.0, sin(a))   # cradle in-plane "up"
N = cq.Vector( sin(a), 0.0, cos(a))   # cradle face normal (forward + up)
uz, nz = U.z, N.z

# ---------------- base ----------------
base = cq.Workplane("XY").circle(BASE_D / 2.0).extrude(BASE_H)
relief = (cq.Workplane("XY").circle(33.5)
          .workplane(offset=25.0).circle(8.5).loft())
base = base.cut(relief)
base = base.edges(cq.selectors.NearestToPointSelector((BASE_D / 2.0, 0, 0))).chamfer(2.0)
base = base.edges(cq.selectors.NearestToPointSelector((BASE_D / 2.0, 0, BASE_H))).chamfer(2.0)

# ---------------- stem: tapered blade ----------------
stem = (cq.Workplane("XY")
        .workplane(offset=BASE_H - 5.0).rect(16.0, 40.0)
        .workplane(offset=STEM_TOP - (BASE_H - 5.0)).rect(10.0, 24.0)
        .loft(combine=True))

# ---------------- cradle ----------------
z_top_back = STEM_TOP - WALL * nz          # cradle's top front corner lands on 175
O = cq.Vector(-5.0, 0.0, z_top_back)       # stem top-back corner
ramp = cq.Plane(origin=O, xDir=U, normal=N)
stem = stem.cut(cq.Workplane(ramp).rect(600, 600).extrude(300))

t_bot = (CRADLE_BOT - z_top_back) / uz     # negative
plate = (cq.Workplane(cq.Plane(origin=O + U * (t_bot / 2.0), xDir=U, normal=N))
         .rect(-t_bot, CRADLE_W).extrude(WALL))
lip = (cq.Workplane(cq.Plane(origin=O + U * (t_bot - WALL / 2.0) + N * WALL,
                             xDir=U, normal=N))
       .rect(WALL, CRADLE_W).extrude(LIP_H))

# ---------------- one piece ----------------
result = base.union(stem).union(plate).union(lip)
result = result.edges(cq.selectors.BoxSelector((-9, -21, 34.0), (9, 21, 36.2))).fillet(3.0)
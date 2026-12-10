import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
BASE_R   = 55.0     # base disc radius  (110 dia)
BASE_T   = 12.0     # base thickness
FLARE_R0 = 28.0     # flare bottom radius
FLARE_R1 = 17.0     # flare top radius
FLARE_H  = 14.0     # flare height
POST_R1  = 10.5     # post radius at top
POST_TOP = 197.0    # post top height

TUBE_R   = 12.0     # hanger tube radius
ARC_R    = 50.0     # hanger arc centre-line radius
ARC_CZ   = 146.0    # hanger arc centre height
ARC_HALF = 70.0     # hanger arc half angle (deg)

FOOT_R   = 6.0      # rubber foot recess radius
FOOT_D   = 2.0      # recess depth
FOOT_PCD = 35.0     # recess pitch circle radius

# ---------------- base ----------------
base = cq.Workplane("XY").circle(BASE_R).extrude(BASE_T)
base = base.faces(">Z").edges().fillet(4.0)          # soft top rim
base = base.faces("<Z").edges().chamfer(1.5)         # bottom chamfer
foot_pts = [(FOOT_PCD * math.cos(math.radians(a)), FOOT_PCD * math.sin(math.radians(a)))
            for a in (45, 135, 225, 315)]
base = base.cut(cq.Workplane("XY").pushPoints(foot_pts).circle(FOOT_R).extrude(FOOT_D))
assert base.solids().size() == 1, "base"

# ---------------- column : flared foot + tapered post ----------------
flare = (cq.Workplane("XY").workplane(offset=BASE_T).circle(FLARE_R0)
         .workplane(offset=FLARE_H).circle(FLARE_R1).loft())
post = (cq.Workplane("XY").workplane(offset=BASE_T + FLARE_H).circle(FLARE_R1)
        .workplane(offset=POST_TOP - (BASE_T + FLARE_H)).circle(POST_R1).loft())
column = flare.union(post).faces("<Z").edges().fillet(3.0)
assert column.solids().size() == 1, "column"

# ---------------- hanger : arc tube (torus segment) ----------------
th = math.radians(ARC_HALF)
hanger = (cq.Workplane("XY")
          .center(ARC_R * math.sin(th), ARC_R * math.cos(th))   # arc start, in XY
          .circle(TUBE_R)
          .revolve(2 * ARC_HALF, (0, 0, 0), (0, 0, 1))          # ring in XY, axis Z
          .rotate((0, 0, 0), (1, 0, 0), 90.0)                   # ring into XZ
          .translate((0, 0, ARC_CZ)))
assert hanger.solids().size() == 1, "hanger"

result = base.union(column).union(hanger)
assert result.solids().size() == 1, "final"
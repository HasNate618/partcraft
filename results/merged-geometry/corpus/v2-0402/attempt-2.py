import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
BASE_R   = 55.0     # base disc radius  (110 dia)
BASE_T   = 12.0     # base thickness
FLARE_R0 = 28.0     # flare bottom radius
FLARE_R1 = 17.0     # flare top radius
FLARE_H  = 14.0     # flare height
POST_R1  = 10.5     # post radius at top
POST_TOP = 199.0    # post top height

TUBE_R   = 12.0     # hanger tube radius
ARC_R    = 50.0     # hanger arc centre-line radius
ARC_CZ   = 148.0    # hanger arc centre height
BAR_HALF = 49.0     # half length of hanger bar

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

# ---------------- column (flared foot + tapered post) ----------------
flare = (cq.Workplane("XY").workplane(offset=BASE_T).circle(FLARE_R0)
         .workplane(offset=FLARE_H).circle(FLARE_R1).loft())
post = (cq.Workplane("XY").workplane(offset=BASE_T + FLARE_H).circle(FLARE_R1)
        .workplane(offset=POST_TOP - (BASE_T + FLARE_H)).circle(POST_R1).loft())
column = flare.union(post).faces("<Z").edges().fillet(3.0)

# ---------------- hanger : torus segment ----------------
# circular profile in XZ, revolved about a Y-axis line at height ARC_CZ -> torus
hanger = (cq.Workplane("XZ").center(ARC_R, ARC_CZ).circle(TUBE_R)
          .revolve(360.0, (0, 0, ARC_CZ), (0, 1, ARC_CZ)))
# keep only the upper arc, trim the ends flat at x = +/- BAR_HALF
keep = (cq.Workplane("XY", origin=(-BAR_HALF, -(TUBE_R + 1.0), 140.0))
        .box(2 * BAR_HALF, 2 * TUBE_R + 2.0, 120.0, centered=(False, False, False)))
hanger = hanger.intersect(keep)

result = base.union(column).union(hanger)
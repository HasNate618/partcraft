import cadquery as cq
import math

BASE_R, BASE_T = 55.0, 12.0
FLARE_R0, FLARE_R1, FLARE_H = 28.0, 17.0, 14.0
POST_R1, POST_TOP = 10.5, 199.0
TUBE_R, ARC_R, ARC_CZ, BAR_HALF = 12.0, 50.0, 148.0, 49.0
FOOT_R, FOOT_D, FOOT_PCD = 6.0, 2.0, 35.0

base = cq.Workplane("XY").circle(BASE_R).extrude(BASE_T)
assert base.solids().size() == 1, "A extrude"
base_f = base.faces(">Z").edges().fillet(4.0)
assert base_f.solids().size() == 1, "B top fillet"
base_c = base_f.faces("<Z").edges().chamfer(1.5)
assert base_c.solids().size() == 1, "C chamfer"
foot_pts = [(FOOT_PCD * math.cos(math.radians(a)), FOOT_PCD * math.sin(math.radians(a)))
            for a in (45, 135, 225, 315)]
base = base_c.cut(cq.Workplane("XY").pushPoints(foot_pts).circle(FOOT_R).extrude(FOOT_D))
assert base.solids().size() == 1, "D foot cut"

flare = (cq.Workplane("XY").workplane(offset=BASE_T).circle(FLARE_R0)
         .workplane(offset=FLARE_H).circle(FLARE_R1).loft())
assert flare.solids().size() == 1, "E flare"
post = (cq.Workplane("XY").workplane(offset=BASE_T + FLARE_H).circle(FLARE_R1)
        .workplane(offset=POST_TOP - (BASE_T + FLARE_H)).circle(POST_R1).loft())
assert post.solids().size() == 1, "F post"
col = flare.union(post)
assert col.solids().size() == 1, "G col union"
column = col.faces("<Z").edges().fillet(3.0)
assert column.solids().size() == 1, "H col fillet"

hanger = (cq.Workplane("XZ").center(ARC_R, ARC_CZ).circle(TUBE_R)
          .revolve(360.0, (0, 0, ARC_CZ), (0, 1, ARC_CZ)))
assert hanger.solids().size() == 1, "I revolve"
keep = (cq.Workplane("XY", origin=(-BAR_HALF, -(TUBE_R + 1.0), 140.0))
        .box(2 * BAR_HALF, 2 * TUBE_R + 2.0, 120.0, centered=(False, False, False)))
assert keep.solids().size() == 1, "J box"
hanger = hanger.intersect(keep)
assert hanger.solids().size() == 1, "K intersect"

result = base.union(column).union(hanger)
assert result.solids().size() == 1, "L final"
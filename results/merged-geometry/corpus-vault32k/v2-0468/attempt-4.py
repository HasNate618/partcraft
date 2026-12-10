import cadquery as cq
from math import radians, sin, cos

BASE_DIA, BASE_THK = 130.0, 8.0
POST_DIA, POST_HGT = 20.0, 160.0
YOKE_LEN, CRADLE_R, WALL_THK = 180.0, 40.0, 12.0
YOKE_R_OUT = CRADLE_R + WALL_THK
ARC_HALF = 60.0
GUSSET_THK, GUSSET_TOP, GUSSET_BOT, GUSSET_REACH = 5.0, 175.0, 120.0, 45.0
FIL_R = 6.1
HOOK_W, HOOK_Z, HOOK_LEN, HOOK_THK = 25.0, 90.0, 40.0, 8.0
HOOK_LIP_H, HOOK_LIP_T = 20.0, 8.0

post_top = BASE_THK + POST_HGT
axis_z = post_top + YOKE_R_OUT

def polar(r, deg):
    a = radians(deg)
    return (r * cos(a), axis_z + r * sin(a))

def centre_y(wp):
    bb = wp.val().BoundingBox()
    return wp.translate((0, -(bb.ymin + bb.ymax) / 2, 0))

def centre_x(wp):
    bb = wp.val().BoundingBox()
    return wp.translate((-(bb.xmin + bb.xmax) / 2, 0, 0))

base = cq.Workplane("XY").circle(BASE_DIA / 2).extrude(BASE_THK)
post = cq.Workplane("XY").circle(POST_DIA / 2).extrude(post_top + 8)
k = 0.70711
collar = (cq.Workplane("XZ")
          .moveTo(POST_DIA / 2 - 0.1, 6.0)
          .lineTo(POST_DIA / 2 + FIL_R, 6.0)
          .threePointArc((POST_DIA / 2 + FIL_R * (1 - k), 13.0 - FIL_R * k),
                         (POST_DIA / 2 - 0.1, 13.0))
          .close()
          .revolve(360, (0, 0, 0), (0, 0, 1)))
a_lo, a_hi = -90 - ARC_HALF, -90 + ARC_HALF
yoke = centre_x(cq.Workplane("YZ")
                .moveTo(*polar(YOKE_R_OUT, a_lo))
                .threePointArc(polar(YOKE_R_OUT, -90), polar(YOKE_R_OUT, a_hi))
                .lineTo(*polar(CRADLE_R, a_hi))
                .threePointArc(polar(CRADLE_R, -90), polar(CRADLE_R, a_lo))
                .close().extrude(YOKE_LEN))
gusset = centre_y(cq.Workplane("XZ")
                  .polyline([(-GUSSET_REACH, GUSSET_TOP), (GUSSET_REACH, GUSSET_TOP),
                             (POST_DIA / 2, GUSSET_BOT), (-POST_DIA / 2, GUSSET_BOT)])
                  .close().extrude(GUSSET_THK))

def hook(sign):
    arm = (cq.Workplane("XY").box(HOOK_W, HOOK_LEN, HOOK_THK)
           .translate((0, sign * HOOK_LEN / 2, HOOK_Z + HOOK_THK / 2)))
    lip = (cq.Workplane("XY").box(HOOK_W, HOOK_LIP_T, HOOK_LIP_H + 6.0)
           .translate((0, sign * (HOOK_LEN - HOOK_LIP_T / 2),
                       HOOK_Z + HOOK_THK + HOOK_LIP_H / 2 - 3.0)))
    return arm.union(lip)

report = []
w = base
report.append(("base", len(w.val().Solids())))
for name, part in [("collar", collar), ("post", post), ("yoke", yoke),
                   ("gusset", gusset), ("hookP", hook(1)), ("hookM", hook(-1))]:
    w = w.union(part)
    report.append((name, len(w.val().Solids())))
for i, s in enumerate(w.val().Solids()):
    bb = s.BoundingBox()
    report.append(("solid%d" % i, round(s.Volume()),
                   (round(bb.xmin), round(bb.xmax), round(bb.ymin),
                    round(bb.ymax), round(bb.zmin), round(bb.zmax))))
raise ValueError(repr(report))
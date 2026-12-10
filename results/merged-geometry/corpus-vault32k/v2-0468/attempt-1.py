import cadquery as cq
from math import radians, sin, cos

# ---------------- parameters (mm) ----------------
BASE_DIA, BASE_THK = 130.0, 8.0          # round base
POST_DIA, POST_HGT = 20.0, 160.0         # central post

YOKE_LEN   = 180.0                       # overall width of top yoke
CRADLE_R   = 40.0                        # cradle radius
WALL_THK   = 12.0                        # yoke wall thickness
YOKE_R_OUT = CRADLE_R + WALL_THK         # 52 outer radius of yoke section
ARC_HALF   = 60.0                        # yoke arc sweep each side of bottom

GUSSET_THK, GUSSET_TOP, GUSSET_BOT, GUSSET_REACH = 5.0, 175.0, 120.0, 45.0

HOOK_W, HOOK_Z, HOOK_LEN, HOOK_THK = 25.0, 90.0, 40.0, 8.0
HOOK_LIP_H, HOOK_LIP_T = 20.0, 8.0

post_top = BASE_THK + POST_HGT          # 168 -> 160 mm of post above base
axis_z   = post_top + YOKE_R_OUT        # 220 -> cradle arc axis

def polar(r, deg):
    a = radians(deg)
    return (r * cos(a), axis_z + r * sin(a))

# ---------------- base ----------------
base = cq.Workplane("XY").circle(BASE_DIA / 2).extrude(BASE_THK)

# ---------------- post (runs into yoke for a solid joint) ----------------
post = cq.Workplane("XY").circle(POST_DIA / 2).extrude(post_top + 8)

# ---------------- curved top yoke with 40 mm cradle ----------------
a_lo, a_hi = -90 - ARC_HALF, -90 + ARC_HALF
yoke = (cq.Workplane("YZ")
        .moveTo(*polar(YOKE_R_OUT, a_lo))
        .threePointArc(polar(YOKE_R_OUT, -90), polar(YOKE_R_OUT, a_hi))
        .lineTo(*polar(CRADLE_R, a_hi))
        .threePointArc(polar(CRADLE_R, -90), polar(CRADLE_R, a_lo))
        .close()
        .extrude(YOKE_LEN)
        .translate((-YOKE_LEN / 2, 0, 0)))

# ---------------- 5 mm gusset fin (sits in yoke wall, hidden top edge) ----------------
gusset = (cq.Workplane("XZ")
          .polyline([(-GUSSET_REACH, GUSSET_TOP), (GUSSET_REACH, GUSSET_TOP),
                     (POST_DIA / 2, GUSSET_BOT), (-POST_DIA / 2, GUSSET_BOT)])
          .close()
          .extrude(GUSSET_THK)
          .translate((0, GUSSET_THK / 2, 0)))

# ---------------- 25 mm wide controller hooks at 90 mm ----------------
def hook(sign):
    arm = (cq.Workplane("XY").box(HOOK_W, HOOK_LEN, HOOK_THK)
           .translate((0, sign * HOOK_LEN / 2, HOOK_Z + HOOK_THK / 2)))
    lip = (cq.Workplane("XY").box(HOOK_W, HOOK_LIP_T, HOOK_LIP_H)
           .translate((0, sign * (HOOK_LEN - HOOK_LIP_T / 2),
                       HOOK_Z + HOOK_THK + HOOK_LIP_H / 2)))
    return arm.union(lip)

result = (base.union(post).union(yoke).union(gusset)
          .union(hook(1)).union(hook(-1)))
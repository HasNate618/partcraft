import cadquery as cq
import math

# ---------------- nominal dimensions (mm) ----------------
R_TOP_OUT = 60.0          # 120 mm top opening
R_SPOUT_OUT = 12.5        # 25 mm spout
Z_SPOUT_BOT = 0.0
Z_SPOUT_TOP = 40.0        # spout 40 mm long
Z_MOUTH = 130.0           # conical taper 90 mm tall
WALL = 2.5                # wall thickness, measured perpendicular to surface

slope = (R_TOP_OUT - R_SPOUT_OUT) / (Z_MOUTH - Z_SPOUT_TOP)      # dr/dz = 0.52778
seg = math.hypot(R_TOP_OUT - R_SPOUT_OUT, Z_MOUTH - Z_SPOUT_TOP)  # 101.77

# perpendicular offset -> horizontal offset of the inner cone surface
dh = WALL * (Z_MOUTH - Z_SPOUT_TOP) / seg
R_TOP_IN = R_TOP_OUT - dh          # 57.17
R_BOT_IN = R_SPOUT_OUT - dh        # 10.29 at z = 40 (inner line)
R_SPOUT_IN = R_SPOUT_OUT - WALL    # 10.0 bore in the spout

# ---------------- outer body: spout + cone ----------------
spout = cq.Solid.makeCylinder(R_SPOUT_OUT, Z_SPOUT_TOP,
                              cq.Vector(0, 0, Z_SPOUT_BOT), cq.Vector(0, 0, 1))
cone = cq.Solid.makeCone(R_SPOUT_OUT, R_TOP_OUT, Z_MOUTH - Z_SPOUT_TOP,
                         cq.Vector(0, 0, Z_SPOUT_TOP), cq.Vector(0, 0, 1))
body = spout.fuse(cone)

# ---------------- flat handle tab ----------------
# 6 mm wide, projecting 30 mm beyond the rim, flat, top face flush with the rim
TAB_W = 6.0
TAB_T = 6.0
TAB_REACH = R_TOP_OUT + 30.0     # outer tip at r = 90
tab = (
    cq.Workplane("XY")
    .workplane(offset=Z_MOUTH - TAB_T)
    .center((45.0 + TAB_REACH) / 2.0, 0)
    .rect(TAB_REACH - 45.0, TAB_W)
    .extrude(TAB_T)
)
# round off the outer tip (radius = half the tab width)
tab = tab.edges("|Z").fillet(TAB_W / 2.0 - 1e-4)
body = body.fuse(tab.val())

# ---------------- inner bore (open through) ----------------
inner_cone = cq.Solid.makeCone(R_BOT_IN, R_TOP_IN + slope * 10.0,
                               (Z_MOUTH - Z_SPOUT_TOP) + 10.0,
                               cq.Vector(0, 0, Z_SPOUT_TOP), cq.Vector(0, 0, 1))
inner_cyl = cq.Solid.makeCylinder(R_SPOUT_IN, Z_SPOUT_TOP + 1.5,
                                 cq.Vector(0, 0, Z_SPOUT_BOT - 1.0), cq.Vector(0, 0, 1))
cutter = inner_cone.fuse(inner_cyl)

funnel = body.cut(cutter)

# small blend where the tab meets the outer wall
try:
    funnel = funnel.clean()
except Exception:
    pass

result = funnel
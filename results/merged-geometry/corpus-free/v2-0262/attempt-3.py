import math

import cadquery as cq

# ---- parameters (mm) ----
R_MOUTH  = 40.0   # outer radius of conical mouth  (80 dia)
R_SPOUT  = 9.0    # outer radius of spout          (18 dia)
R_BORE   = 7.0    # spout bore radius              (14 dia -> 2 mm wall)
CONE_H   = 60.0   # cone height
SPOUT_H  = 30.0   # spout length
GROOVE_W = 4.0    # vent groove width
GROOVE_D = 1.0    # vent groove radial depth

# ---- outer body: spout cylinder + cone ----
spout = cq.Workplane("XY").circle(R_SPOUT).extrude(SPOUT_H)
cone = cq.Workplane(obj=cq.Solid.makeCone(R_SPOUT, R_MOUTH, CONE_H, cq.Vector(0, 0, SPOUT_H)))
body = spout.union(cone)

# ---- inner cavity: straight bore + matching inner cone (2 mm wall) ----
bore = cq.Workplane("XY").circle(R_BORE).extrude(SPOUT_H)
inner_cone = cq.Workplane(
    obj=cq.Solid.makeCone(R_BORE, R_MOUTH - 2.0, CONE_H, cq.Vector(0, 0, SPOUT_H))
)
result = body.cut(bore).cut(inner_cone)

# ---- vent groove: 4 mm wide, 1 mm deep, full length of the spout ----
z0 = -2.0
h = SPOUT_H - z0
env = cq.Workplane("XY").workplane(offset=z0).circle(R_SPOUT + 2.0).extrude(h)
# radial-sided sector: 4 mm wide at the 18 mm OD, so the mouth edges are clean 90 deg steps
half_ang = math.asin((GROOVE_W / 2.0) / R_SPOUT)
rr = 14.0
yy = rr * math.tan(half_ang)
keep = (
    cq.Workplane("XY")
    .workplane(offset=z0)
    .moveTo(0, 0)
    .lineTo(rr, -yy)
    .lineTo(rr, yy)
    .close()
    .extrude(h)
)
core = cq.Workplane("XY").workplane(offset=z0).circle(R_SPOUT - GROOVE_D).extrude(h)
groove = env.intersect(keep).cut(core)
result = result.cut(groove)
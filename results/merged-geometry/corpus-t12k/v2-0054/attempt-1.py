import cadquery as cq
import math

# ---------- parameters ----------
R_PLATE = 35.0      # 70 mm backplate
T_PLATE = 5.0       # 5 mm thick
R_ROD   = 4.0       # 8 mm hook body
R_BALL  = 6.0       # 12 mm ball tip
BEND    = 14.0      # hook bend radius
FILLET  = 1.5

# ---------- backplate: y in [-5, 0], front face at y=0 ----------
plate = cq.Workplane("XZ").circle(R_PLATE).extrude(T_PLATE)
plate = plate.edges().fillet(FILLET)

# ---------- smooth boss blending rod into plate face ----------
# profile in (y, z=radius) plane, revolved about global Y axis
boss_profile = (
    cq.Workplane("YZ")
    .moveTo(0.0, 0.0)
    .lineTo(0.0, 12.0)
    .threePointArc((2.3431, 6.3431), (8.0, 4.0))
    .lineTo(8.0, 0.0)
    .close()
)
boss = boss_profile.revolve(360, (0.0, 0.0), (1.0, 0.0))

# ---------- J-hook sweep path (in YZ plane, x = 0) ----------
y1 = 27.0                       # end of straight arm
y2 = y1 + BEND                  # 41
zb1 = -BEND                     # -14
zb2 = -28.0                     # bottom of straight drop
y3 = y1                         # 27 -> 180 deg bend centre
ytip = y3 - BEND                # 13
# 90 deg bend mid point
mid1 = (y1 + BEND * math.cos(math.radians(45)),
        -BEND + BEND * math.sin(math.radians(45)))
# 180 deg bend: centre (27,-28), bottom point (27,-42)
path = (
    cq.Workplane("YZ")
    .moveTo(0.0, 0.0)
    .lineTo(y1, 0.0)
    .threePointArc(mid1, (y2, zb1))
    .lineTo(y2, zb2)
    .threePointArc((y3, zb2 - BEND), (ytip, zb2))
    .lineTo(ytip, -16.0)
)

hook = (
    cq.Workplane(cq.Plane(origin=(0, 0, 0), xDir=(1, 0, 0), normal=(0, 1, 0)))
    .circle(R_ROD)
    .sweep(path, transition="right")
)

# ---------- ball tip ----------
ball = cq.Workplane("XY").sphere(R_BALL).translate((0.0, ytip, -16.0))

# ---------- assemble ----------
result = plate.union(boss).union(hook).union(ball)

# ---------- two 4 mm screw holes through the plate ----------
hole_cut = (
    cq.Workplane("XZ")
    .pushPoints([(0.0, 22.0), (0.0, -22.0)])
    .circle(2.0)
    .extrude(7.0)
)
result = result.cut(hole_cut)

result = result.clean()
import cadquery as cq
import math

W, D, H = 90.0, 70.0, 120.0          # width (X), depth (Y), overall height (Z)
T, FT = 2.5, 3.0                     # wall thickness, floor thickness
ANG = 25.0                           # slope of top face
tilt = math.tan(math.radians(ANG))
z_front = H - D * tilt               # front height of the sloped top face

s = math.sqrt(1.0 + tilt * tilt)
n_out = cq.Vector(0.0, -tilt / s, 1.0 / s)   # outward normal of the sloped face
n_in = n_out.multiply(-1.0)                  # drilling direction (into material)

# ---- outer body: box with a 25 deg sloped top (rises towards the back) ----
outer_pts = [(0.0, 0.0), (D, 0.0), (D, H), (0.0, z_front)]
outer = (
    cq.Workplane("YZ")
    .polyline(outer_pts)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0.0, 0.0))
)

# ---- inner cavity: 2.5 mm walls, 3 mm floor, ceiling parallel to the slope ----
p_top = cq.Vector(0.0, 0.0, z_front).add(n_in.multiply(T))   # offset ceiling line point


def ztop(y):
    return p_top.z + (y - p_top.y) * tilt


inner_pts = [(T, FT), (D - T, FT), (D - T, ztop(D - T)), (T, ztop(T))]
inner = (
    cq.Workplane("YZ")
    .polyline(inner_pts)
    .close()
    .extrude(W - 2.0 * T)
    .translate((-(W - 2.0 * T) / 2.0, 0.0, 0.0))
)

result = outer.cut(inner)

# ---- six 12 mm holes, 20 mm deep, normal to the sloped face ----
R = 6.0
DEPTH = 20.0
pilot = 6.0
for yc in (21.0, 49.0):
    for xc in (-30.0, 0.0, 30.0):
        p = cq.Vector(xc, yc, z_front + yc * tilt)
        start = p.add(n_out.multiply(pilot))
        hole = cq.Solid.makeCylinder(R, DEPTH + pilot, start, n_in)
        result = result.cut(hole)

result = result.clean()
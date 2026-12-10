import cadquery as cq
import math

H = 102.0
r_out = 34.0
r_foot = 37.0
rim_r = 3.0
r_in_top = 30.0
r_in_bot = 28.0
s45 = math.sin(math.pi / 4.0)
c45 = math.cos(math.pi / 4.0)

# closed silhouette profile on the XZ plane (local x = radius, local y = height)
prof = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(r_foot - 2.0, 0)
    .threePointArc((r_foot - 2.0 + 2.0 * s45, 2.0 - 2.0 * c45), (r_foot, 2.0))
    .lineTo(r_foot, 7.0)
    .lineTo(r_out, 10.0)          # tapered foot
    .lineTo(r_out, H - rim_r)
    .threePointArc((r_out - rim_r + rim_r * s45, H - rim_r + rim_r * c45),
                   (r_out - rim_r, H))
    .lineTo(r_in_top, H)          # rim flat
    .lineTo(r_in_bot, 14.0)       # inner taper
    .threePointArc((r_in_bot - 2.0 + 2.0 * c45, 14.0 - 2.0 * s45),
                   (r_in_bot - 2.0, 12.0))
    .lineTo(0, 12.0)
    .close()
)
result = prof.revolve(360, (0, 0, 0), (0, 1, 0))

# decorative vertical flutes with rounded closed ends
n_fl = 18
cr = 3.2
depth = 1.5
dist = r_out + cr - depth
z0, z1 = 20.0, 90.0
pts = [(dist * math.cos(2 * math.pi * i / n_fl),
        dist * math.sin(2 * math.pi * i / n_fl)) for i in range(n_fl)]

cutters = (
    cq.Workplane("XY")
    .workplane(offset=z0)
    .pushPoints(pts)
    .circle(cr)
    .extrude(z1 - z0)
    .edges(">Z").fillet(cr - 0.02)
    .edges("<Z").fillet(cr - 0.02)
)
result = result.cut(cutters).clean()
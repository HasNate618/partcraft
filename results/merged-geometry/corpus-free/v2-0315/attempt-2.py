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

prof = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(r_foot - 2.0, 0)
    .threePointArc((r_foot - 2.0 + 2.0 * s45, 2.0 - 2.0 * c45), (r_foot, 2.0))
    .lineTo(r_foot, 7.0)
    .lineTo(r_out, 10.0)
    .lineTo(r_out, H - rim_r)
    .threePointArc((r_out - rim_r + rim_r * s45, H - rim_r + rim_r * c45),
                   (r_out - rim_r, H))
    .lineTo(r_in_top, H)
    .lineTo(r_in_bot, 14.0)
    .threePointArc((r_in_bot - 2.0 + 2.0 * c45, 14.0 - 2.0 * s45),
                   (r_in_bot - 2.0, 12.0))
    .lineTo(0, 12.0)
    .close()
)
result = prof.revolve(360, (0, 0, 0), (0, 0, 1))
import cadquery as cq
import math

L, W, H, T = 100.0, 56.0, 32.0, 4.0
R_PLAN, R_TOP = 9.0, 5.0
tip_ch = 1.5
slope_z = lambda x: T - (H - T) * (x - L / 2) / L

foot = cq.Workplane("XY").rect(L, W).extrude(H + 10).translate((0, 0, -5))
foot = foot.edges("|Z").fillet(R_PLAN)

prof = (
    cq.Workplane("XZ")
    .moveTo(-L / 2, 0)
    .lineTo(L / 2, 0)
    .lineTo(L / 2, T - 1.0)
    .lineTo(L / 2 - tip_ch, slope_z(L / 2 - tip_ch))
    .lineTo(-L / 2, H)
    .close()
)
wedge = prof.extrude(2 * W + 20).translate((0, W + 10, 0))
body = wedge.intersect(foot)

for e in body.edges().vals():
    c = e.Center()
    if c.z > 25:
        print("edge z=%.2f x=%.2f y=%.2f len=%.2f type=%s" % (c.z, c.x, c.y, e.Length(), e.geomType()))

result = body
import cadquery as cq
import math

disc_r, thick = 35.0, 6.0
groove_w, groove_depth, pitch = 3.0, 4.0, 5.0
boss_d, boss_h = 10.0, 4.0
hole_d, hole_x = 5.0, 31.0
r0, turns, n = 8.0, 3.5, 300

# plain disc + boss, no chamfers / no revolve
disc = cq.Workplane("XY").circle(disc_r).extrude(thick)
boss = cq.Workplane("XY", origin=(0, 0, thick)).circle(boss_d / 2.0).extrude(boss_h)
body = disc.union(boss)
print("after union:", len(body.solids().vals()))

theta_max = turns * 2.0 * math.pi
outer_pts, inner_pts = [], []
for i in range(n + 1):
    th = theta_max * i / n
    rc = r0 + pitch * th / (2.0 * math.pi)
    co, si = math.cos(th), math.sin(th)
    outer_pts.append(((rc + groove_w / 2.0) * co, (rc + groove_w / 2.0) * si))
    inner_pts.append(((rc - groove_w / 2.0) * co, (rc - groove_w / 2.0) * si))
band = outer_pts + inner_pts[::-1]
groove = (cq.Workplane("XY", origin=(0, 0, thick - groove_depth))
          .polyline(band).close().extrude(groove_depth + 1.0))
print("groove solids:", len(groove.solids().vals()))
body = body.cut(groove)
print("after groove:", len(body.solids().vals()))

hang = (cq.Workplane("XY", origin=(-hole_x, 0, -1.0))
        .circle(hole_d / 2.0).extrude(thick + 2.0))
body = body.cut(hang)
print("after hole:", len(body.solids().vals()))

result = body.val()
import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
disc_d       = 70.0
disc_r       = disc_d / 2.0
thick        = 6.0
groove_w     = 3.0
groove_depth = 4.0
pitch        = 5.0
boss_d       = 10.0
boss_h       = 4.0
hole_d       = 5.0
hole_x       = 31.0
r0           = 8.0
turns        = 3.5
n            = 320

# ---------------- edge picker ----------------
class Sel(cq.selectors.Selector):
    def __init__(self, f):
        super().__init__()
        self.f = f

    def filter(self, objectList):
        return [o for o in objectList if self.f(o)]


def ring_edge(z, xlen):
    """Circular edge lying flat at height z with the given diameter."""
    def f(e):
        b = e.BoundingBox()
        return (abs(b.zmin - z) < 1e-4 and abs(b.zmax - z) < 1e-4
                and abs((b.xmax - b.xmin) - xlen) < 1e-2)
    return Sel(f)


# ---------------- disc + centre boss ----------------
body = cq.Workplane("XY").circle(disc_r).extrude(thick)
body = body.union(cq.Workplane("XY", origin=(0, 0, thick))
                  .circle(boss_d / 2.0).extrude(boss_h))

# soft edges: bottom rim, top rim, boss top
body = body.edges(ring_edge(0.0, disc_d)).chamfer(0.6)
body = body.edges(ring_edge(thick, disc_d)).chamfer(0.6)
body = body.edges(ring_edge(thick + boss_h, boss_d)).chamfer(0.4)

# ---------------- spiral groove: extruded archimedean band ----------------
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
          .polyline(band).close()
          .extrude(groove_depth + 1.0))     # floor at z = 2, clears top face
body = body.cut(groove)

# ---------------- hanging hole ----------------
hang = (cq.Workplane("XY", origin=(-hole_x, 0, -1.0))
        .circle(hole_d / 2.0).extrude(thick + 2.0))
body = body.cut(hang)

result = body.val()
import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
disc_d        = 70.0          # disc diameter
disc_r        = disc_d / 2.0
thick         = 6.0           # disc thickness
groove_w      = 3.0           # channel width
groove_depth  = 4.0           # channel depth into top face
pitch         = 5.0           # spiral pitch
boss_d        = 10.0          # centre boss diameter
boss_h        = 4.0           # boss height above top face
hole_d        = 5.0           # hanging hole diameter
hole_x        = 31.0          # hanging hole radial position
r0            = 8.0           # spiral start radius (centre line)
turns         = 3.5           # number of spiral turns
n             = 300           # polyline resolution of the spiral

top = thick                   # top face of the disc

# ---------------- revolved body (disc + boss + chamfers) ----------------
prof = [
    (0.0, 0.0),
    (disc_r - 0.6, 0.0),          # bottom face
    (disc_r, 0.6),                # bottom rim chamfer
    (disc_r, thick - 0.6),        # outer rim
    (disc_r - 0.6, thick),        # top rim chamfer
    (boss_d / 2.0, thick),        # top face in to the boss
    (boss_d / 2.0, top + boss_h - 0.4),
    (boss_d / 2.0 - 0.4, top + boss_h),   # boss top chamfer
    (0.0, top + boss_h),
]
body = (cq.Workplane("XZ")
        .polyline(prof).close()
        .revolve(360, (0, 0, 0), (0, 0, 1)))

# ---------------- spiral groove (extruded spiral band) ----------------
theta_max = turns * 2.0 * math.pi
outer_pts, inner_pts = [], []
for i in range(n + 1):
    th = theta_max * i / n
    rc = r0 + pitch * th / (2.0 * math.pi)
    co, si = math.cos(th), math.sin(th)
    ro = rc + groove_w / 2.0
    ri = rc - groove_w / 2.0
    outer_pts.append((ro * co, ro * si))
    inner_pts.append((ri * co, ri * si))

band = outer_pts + inner_pts[::-1]

groove = (cq.Workplane("XY", origin=(0, 0, top - groove_depth))
          .polyline(band).close()
          .extrude(groove_depth + 1.0))          # floor at z=2, clears top face

body = body.cut(groove)

# ---------------- hanging hole ----------------
hang = (cq.Workplane("XY", origin=(-hole_x, 0, -1.0))
        .circle(hole_d / 2.0)
        .extrude(thick + 2.0))
body = body.cut(hang)

result = body.val()
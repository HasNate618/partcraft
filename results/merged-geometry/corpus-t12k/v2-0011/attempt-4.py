import cadquery as cq
import math

# ---- overall envelope ----
L, W, H = 110.0, 75.0, 20.0
wall = 3.0
foot_h = 3.0
foot_d = 8.0
body_h = H - foot_h          # 17 mm of body above the feet

ix = L - 2 * wall            # 104 inner length
iy = W - 2 * wall            # 69  inner width

# ---- 10 deg sloped floor: falls toward the low side (y = -37.5) ----
ang = math.radians(10.0)
rise = iy * math.tan(ang)    # 12.17 mm of fall across the inner width
z_low = 1.5                  # floor height at the low (drain) edge
z_high = z_low + rise

# ---- body ----
body = cq.Workplane("XY").box(L, W, body_h, centered=(True, True, False))
body = body.edges("|Z").fillet(10)
# round the outer rim edge (done before hollowing so the 3 mm rim stays clean)
body = body.faces(">Z").edges("<XY").fillet(1.5)

# ---- interior cavity cut: rectangular prism with a sloped bottom ----
pts = [(-iy / 2, z_low),
       (iy / 2, z_high),
       (iy / 2, body_h + 6),
       (-iy / 2, body_h + 6)]
cavity = (cq.Workplane("YZ")
          .polyline(pts).close()
          .extrude(ix)
          .translate((-ix / 2, 0, 0)))
body = body.cut(cavity)

# ---- 6 mm drain slot: notch through the low wall and floor ----
# 6 mm measured from the outer face (y=-37.5) to y=-31.5, opened out past the wall
slot = (cq.Workplane("XY")
        .box(60, 7, 5, centered=(True, True, True))
        .translate((0, -35.0, 0.5)))
body = body.cut(slot)

# ---- four 8 mm feet ----
foot_pts = [(-43, -25.5), (-43, 25.5), (43, -25.5), (43, 25.5)]
feet = (cq.Workplane("XY")
        .workplane(offset=-foot_h)
        .pushPoints(foot_pts)
        .circle(foot_d / 2)
        .extrude(foot_h))

result = body.union(feet).translate((0, 0, foot_h))
import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
# Standard Crayola crayon: ~88 long x ~11 dia
hole_d        = 13.4      # bore, generous clearance for small hands
wall          = 2.0
tube_od       = hole_d + 2*wall      # 17.4
pitch         = 17.0      # centre spacing (slight overlap -> tubes fuse)
height        = 52.0      # crayon sits 52 deep, ~35 sticks out to grab
floor_t       = 5.0       # pocket floor
funnel_depth  = 2.0
funnel_d      = 16.4

# ---- hex-packed pocket centres: 19 pockets (1 + 6 + 6 + 6) ----
pts = [(0.0, 0.0)]
for i in range(6):                                  # ring 1
    a = math.radians(60*i)
    pts.append((pitch*math.cos(a), pitch*math.sin(a)))
for i in range(6):                                  # ring 2, inner
    a = math.radians(60*i + 30)
    r = pitch*math.sqrt(3)
    pts.append((r*math.cos(a), r*math.sin(a)))
for i in range(6):                                  # ring 2, outer
    a = math.radians(60*i)
    r = 2*pitch
    pts.append((r*math.cos(a), r*math.sin(a)))

# ---- body: 19 solid tubes fused (slight overlap keeps the union clean) ----
body = None
for (x, y) in pts:
    t = cq.Workplane("XY").add(cq.Solid.makeCylinder(tube_od/2, height,
                                                   cq.Vector(x, y, 0),
                                                   cq.Vector(0, 0, 1)))
    body = t if body is None else body.union(t)
body = body.clean()

# ---- blind bores, open at the top, floored 5 mm up ----
for (x, y) in pts:
    b = cq.Workplane("XY").add(cq.Solid.makeCylinder(hole_d/2, height - floor_t + 2.0,
                                                   cq.Vector(x, y, floor_t),
                                                   cq.Vector(0, 0, 1)))
    body = body.cut(b)

# ---- funnel the mouth of every pocket ----
for (x, y) in pts:
    c = cq.Workplane("XY").add(cq.Solid.makeCone(hole_d/2 - 0.1, funnel_d/2, funnel_depth + 1.0,
                                                cq.Vector(x, y, height - funnel_depth),
                                                cq.Vector(0, 0, 1)))
    body = body.cut(c)

result = body.clean()
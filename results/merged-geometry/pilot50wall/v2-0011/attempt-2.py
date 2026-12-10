import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
L, W, H = 110.0, 75.0, 20.0      # overall length (X), width (Y), height (Z)
WALL      = 3.0                  # wall thickness
FOOT_D    = 8.0                  # foot diameter
FOOT_H    = 4.0                  # foot height
ANG       = 10.0                 # floor slope angle (deg)
SLOT_W    = 6.0                  # drain slot width

z0 = FOOT_H                      # body underside
z1 = H                           # top rim

ix = L/2 - WALL                  # 52.0   interior half length
iy = W/2 - WALL                  # 34.5   interior half width
t  = math.tan(math.radians(ANG))

z_low  = 5.0                     # floor height at low edge (y = -iy)
z_high = z_low + 2*iy*t          # floor height at high edge (y = +iy)  -> 17.17

# ---------------- outer body ----------------
outer = (cq.Workplane("XY")
         .box(L, W, z1 - z0, centered=(True, True, False))
         .translate((0, 0, z0)))

# ---------------- interior cavity (overshoots the rim) ----------------
interior = (cq.Workplane("XY")
            .box(2*ix, 2*iy, (z1 - z0) + 15.0, centered=(True, True, False))
            .translate((0, 0, z0)))

# ---------------- solid wedge under the 10 deg floor plane ----------------
profile = [(-iy, z0), (-iy, z_low), (iy, z_high), (iy, z0)]
wedge = (cq.Workplane("YZ")
         .polyline(profile).close()
         .extrude(2*ix)
         .translate((-ix, 0, 0)))

body = outer.cut(interior.cut(wedge))

# ---------------- 6 mm drain slot through the low side of the floor ----------------
slot_y0, slot_y1 = -28.5, -22.5  # clears the low wall and the feet
slot = (cq.Workplane("XY")
        .box(2*ix, SLOT_W, 30.0, centered=(True, True, False))
        .translate((0, (slot_y0 + slot_y1)/2.0, z0 - 0.5)))
body = body.cut(slot)

# ---------------- four 8 mm feet underneath ----------------
for sx in (-1, 1):
    for sy in (-1, 1):
        foot = (cq.Workplane("XY")
                .center(sx*47.0, sy*32.0)
                .circle(FOOT_D/2.0)
                .extrude(FOOT_H))
        body = body.union(foot)

# ---------------- soften the top rim ----------------
body = body.faces(">Z").edges().chamfer(1.0)

result = body
import cadquery as cq
import math

# ---- parameters (mm) ----
L, W, H = 120.0, 85.0, 15.0      # outer length, width, rim height
wall = 3.0                        # wall thickness
floor_t = 3.0                     # floor thickness at the front (low end)
slope_deg = 4.0                   # floor slope toward the front (-X end)
tan_s = math.tan(math.radians(slope_deg))

ix0, ix1 = -L/2 + wall, L/2 - wall   # interior x: -57 .. 57
iy0, iy1 = -W/2 + wall, W/2 - wall   # interior y: -39.5 .. 39.5

def floor_z(x):
    # floor top surface: 3 mm at front, rising 4 deg toward the back
    return floor_t + (x - ix0) * tan_s

# ---- outer body ----
result = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))

# ---- hollow interior (full-height cavity) ----
cavity = cq.Workplane("XY").box(2*abs(ix0), 2*abs(iy0), H + 5,
                                centered=(True, True, False))
result = result.cut(cavity)

# ---- sloped floor wedge (solid under the 4-deg slope) ----
wedge = (cq.Workplane("XZ")
         .polyline([(ix0, 0), (ix1, 0), (ix1, floor_z(ix1)), (ix0, floor_z(ix0))])
         .close()
         .extrude(abs(iy0), both=True))
result = result.union(wedge)

# ---- raised platform: top at z=13, i.e. 10 mm above the front floor (z=3) ----
plat_top = floor_z(ix0) + 10.0          # 13.0
plat_t = 2.0
platform = (cq.Workplane("XY").workplane(offset=plat_top - plat_t)
            .box(2*abs(ix0), 2*abs(iy0), plat_t, centered=(True, True, False)))
result = result.union(platform)

# ---- 6 mm wide slots running lengthwise (X) through the platform ----
slot_len = 100.0                        # leaves 7 mm solid ends for stiffness
slot_w = 6.0
pitch = 11.0
for i in range(-3, 4):
    yc = i * pitch
    slot = (cq.Workplane("XY").workplane(offset=plat_top - plat_t - 0.4)
            .center(0, yc)
            .box(slot_len, slot_w, plat_t + 1.0, centered=(True, True, False)))
    result = result.cut(slot)

# ---- 5 mm drain channel cut across the front lip ----
drain = (cq.Workplane("XY").workplane(offset=1.0)
         .center(-L/2 + wall/2, 0)
         .box(2*wall, 5.0, H, centered=(True, True, False)))
result = result.cut(drain)

# ---- four 8 mm diameter feet, 4 mm tall, under the corners ----
for sx in (1, -1):
    for sy in (1, -1):
        foot = (cq.Workplane("XY").workplane(offset=-4.0)
                .center(sx*48.0, sy*30.0)
                .circle(4.0).extrude(5.0))
        result = result.union(foot)

print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)
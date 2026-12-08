import cadquery as cq
import math

# Dome-head thumb screw, all dimensions in mm
head_r = 9.0            # 18 mm diameter hemispherical head
collar_r = 5.0          # 10 mm diameter knurled collar
collar_t = 2.0          # collar thickness
shank_r = 2.5           # M5 shank radius
shank_len = 30.0        # shank length
thread_len = 20.0       # threaded length (lower part of shank)
pitch = 0.8             # M5x0.8 coarse pitch
n_flutes = 16           # straight knurl flutes
chamfer = 0.5           # lead chamfer at tip

z_head_flat = head_r                    # flat face of dome head at z=9
z_collar_bot = z_head_flat - collar_t   # collar bottom at z=7
z_tip = z_collar_bot - shank_len        # shank tip at z=-23

# Head: upper hemisphere, flat face down at z=9
head = (cq.Workplane("XY").sphere(head_r)
        .cut(cq.Workplane("XY").box(30, 30, 20, centered=(True, True, False))
            .translate((0, 0, -20)))
        .translate((0, 0, z_head_flat)))

# Knurled collar under the head
collar = (cq.Workplane("XY").circle(collar_r).extrude(collar_t)
          .translate((0, 0, z_collar_bot)))

# Shank (extended up into the head for a solid union)
shank = (cq.Workplane("XY").circle(shank_r)
         .extrude(z_head_flat - z_tip)
         .translate((0, 0, z_tip)))

result = head.union(collar).union(shank)

# 16 straight (axial) knurl flutes on the collar
flute = (cq.Workplane("XY").center(collar_r, 0).circle(0.6)
         .extrude(collar_t + 1.0)
         .translate((0, 0, z_collar_bot - 0.5)))
for i in range(n_flutes):
    result = result.cut(flute.rotate((0, 0, 0), (0, 0, 1), i * 360.0 / n_flutes))

# M5x0.8 thread over the lower 20 mm: helical V-groove cut into the shank
helix = cq.Wire.makeHelix(pitch, thread_len, shank_r)
thread_cutter = (cq.Workplane("XZ")
    .polyline([(shank_r + 0.1, -0.32), (shank_r + 0.1, 0.32), (shank_r - 0.45, 0)])
    .close()
    .sweep(cq.Workplane(obj=helix), isFrenet=True)
    .translate((0, 0, z_tip)))
result = result.cut(thread_cutter)

# 0.5 mm lead chamfer at the shank tip
cham_cutter = (cq.Workplane("XZ")
    .polyline([(shank_r - chamfer, z_tip), (shank_r + 1.0, z_tip),
               (shank_r + 1.0, z_tip + chamfer), (shank_r, z_tip + chamfer)])
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0)))
result = result.cut(cham_cutter)
import cadquery as cq
import math

core_r = 3.0
thread_pitch = 2.0
thread_depth = 1.0
shank_len = 20.0

helix = cq.Wire.makeHelix(thread_pitch, shank_len - 2.0, core_r)
helix = helix.translate((0, 0, -shank_len + 1.0))
prof = (
    cq.Workplane("XZ", origin=(core_r, 0, -shank_len + 1.0))
    .polyline([(-0.3, -0.85), (thread_depth, -0.25), (thread_depth, 0.25), (-0.3, 0.85)])
    .close()
)
thread = prof.sweep(cq.Workplane(obj=helix), isFrenet=True)
result = thread